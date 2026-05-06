import asyncio
import logging
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.indexer import PolicyIndexer
from app.loaders import SUPPORTED_EXTENSIONS
from app.rag import PolicyRAG
from app.schemas import AskRequest, AskResponse, IndexStats, StatusResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()
indexer = PolicyIndexer(settings)
rag = PolicyRAG(settings, indexer)

app = FastAPI(title=settings.app_name)
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.on_event("startup")
async def startup() -> None:
    await indexer.sync()
    asyncio.create_task(indexer.watch_forever())


@app.get("/")
async def home() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.post("/api/ask", response_model=AskResponse)
async def ask(payload: AskRequest) -> AskResponse:
    try:
        return await rag.ask(payload.question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI 问答失败: {exc}") from exc


@app.post("/api/reindex", response_model=IndexStats)
async def reindex() -> IndexStats:
    try:
        return await indexer.sync()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"索引同步失败: {exc}") from exc


@app.get("/api/status", response_model=StatusResponse)
async def status() -> StatusResponse:
    indexed_files, vector_count = indexer.status()
    return StatusResponse(
        indexed_files=indexed_files,
        vector_count=vector_count,
        policy_dir=str(settings.policy_dir),
        collection=settings.effective_collection_name,
    )


@app.post("/api/upload", response_model=IndexStats)
async def upload_policy(file: UploadFile = File(...)) -> IndexStats:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"不支持的文件类型。支持: {allowed}")

    content = await file.read()
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=413, detail=f"文件超过 {settings.max_upload_size_mb} MB")

    safe_name = Path(file.filename or "policy").name
    target = settings.policy_dir / safe_name
    target.write_bytes(content)
    return await indexer.sync()
