import asyncio
import hashlib
import logging
import os
from pathlib import Path

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import Settings
from app.embeddings import build_embeddings
from app.loaders import is_supported_file, load_document
from app.manifest import Manifest
from app.schemas import IndexStats

logger = logging.getLogger(__name__)
logging.getLogger("chromadb.telemetry.product.posthog").disabled = True


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class PolicyIndexer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.manifest = Manifest(settings.manifest_db)
        self.embeddings = build_embeddings(settings)
        self.vectorstore = Chroma(
            collection_name=settings.effective_collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(settings.chroma_dir),
            client_settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""],
        )
        self._lock = asyncio.Lock()

    def _policy_files(self) -> list[Path]:
        if not self.settings.policy_dir.exists():
            return []
        return sorted(path for path in self.settings.policy_dir.rglob("*") if is_supported_file(path))

    def _relative_key(self, path: Path) -> str:
        return str(path.relative_to(self.settings.policy_dir))

    def _delete_source(self, source_key: str) -> None:
        self.vectorstore.delete(where={"source_key": source_key})

    def _prepare_chunks(self, path: Path, source_key: str) -> list[Document]:
        docs = load_document(path)
        chunks = self.splitter.split_documents(docs)
        for idx, chunk in enumerate(chunks):
            chunk.metadata.update(
                {
                    "source": str(path),
                    "source_key": source_key,
                    "file_name": path.name,
                    "chunk": idx,
                }
            )
        return chunks

    async def sync(self) -> IndexStats:
        async with self._lock:
            return await asyncio.to_thread(self._sync_blocking)

    def _sync_blocking(self) -> IndexStats:
        known = self.manifest.all()
        current_files = self._policy_files()
        current_keys = {self._relative_key(path): path for path in current_files}

        added_or_updated = 0
        removed = 0
        skipped = 0
        chunks_indexed = 0

        for source_key in sorted(set(known) - set(current_keys)):
            logger.info("Removing deleted policy file from index: %s", source_key)
            self._delete_source(source_key)
            self.manifest.remove(source_key)
            removed += 1

        for source_key, path in current_keys.items():
            stat = path.stat()
            digest = file_sha256(path)
            existing = known.get(source_key)
            if existing and existing["sha256"] == digest and existing["size"] == stat.st_size:
                skipped += 1
                continue

            logger.info("Indexing policy file: %s", path)
            self._delete_source(source_key)
            chunks = self._prepare_chunks(path, source_key)
            if chunks:
                ids = [f"{source_key}:{chunk.metadata['chunk']}:{digest[:12]}" for chunk in chunks]
                self.vectorstore.add_documents(chunks, ids=ids)
            self.manifest.upsert(source_key, digest, stat.st_mtime, stat.st_size, len(chunks))
            added_or_updated += 1
            chunks_indexed += len(chunks)

        return IndexStats(
            added_or_updated_files=added_or_updated,
            removed_files=removed,
            skipped_files=skipped,
            chunks_indexed=chunks_indexed,
        )

    async def watch_forever(self) -> None:
        while True:
            try:
                stats = await self.sync()
                if stats.added_or_updated_files or stats.removed_files:
                    logger.info("Policy index synced: %s", stats.model_dump())
            except Exception:
                logger.exception("Policy index sync failed")
            await asyncio.sleep(self.settings.index_scan_interval_seconds)

    def status(self) -> tuple[int, int]:
        collection = self.vectorstore._collection
        return self.manifest.count(), collection.count()
