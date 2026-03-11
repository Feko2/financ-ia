from pydantic import BaseModel


class SearchRequest(BaseModel):
    query: str
    module: str | None = None
    limit: int = 10


class SearchResult(BaseModel):
    document_id: int
    document_title: str
    chunk_text: str
    similarity: float
    source: str
    module: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int


class RAGRequest(BaseModel):
    question: str
    module: str | None = None


class RAGResponse(BaseModel):
    question: str
    answer: str
    sources: list[SearchResult]
