from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Company Policy RAG"
    policy_dir: Path = Path("policies")
    chroma_dir: Path = Path("storage/chroma")
    manifest_db: Path = Path("storage/manifest.sqlite3")
    chroma_collection: str = "company_policies"

    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    openai_base_url: str | None = Field(default=None, validation_alias="OPENAI_BASE_URL")
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    chunk_size: int = 900
    chunk_overlap: int = 150
    retriever_k: int = 5
    index_scan_interval_seconds: int = 30
    max_upload_size_mb: int = 25

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def uses_openai(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def effective_collection_name(self) -> str:
        provider = "openai" if self.uses_openai else "local"
        return f"{self.chroma_collection}_{provider}"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.policy_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    settings.manifest_db.parent.mkdir(parents=True, exist_ok=True)
    return settings
