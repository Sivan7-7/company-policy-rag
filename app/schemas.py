from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class Source(BaseModel):
    source: str
    page: int | None = None
    chunk: int | None = None
    preview: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


class IndexStats(BaseModel):
    added_or_updated_files: int
    removed_files: int
    skipped_files: int
    chunks_indexed: int


class StatusResponse(BaseModel):
    indexed_files: int
    vector_count: int
    policy_dir: str
    collection: str

