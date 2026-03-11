from datetime import datetime

from pydantic import BaseModel

from app.models.document import DocumentModule, DocumentSource, ProcessingStatus


class DocumentCreate(BaseModel):
    source: DocumentSource
    module: DocumentModule
    doc_type: str
    title: str
    raw_text: str
    url: str | None = None
    publication_date: datetime | None = None


class DocumentResponse(BaseModel):
    id: int
    source: DocumentSource
    module: DocumentModule
    doc_type: str
    title: str
    summary: str | None
    url: str | None
    publication_date: datetime | None
    processing_status: ProcessingStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDetail(DocumentResponse):
    raw_text: str
    sentiment_count: int = 0
    risk_signal_count: int = 0
    obligation_count: int = 0
    entity_mention_count: int = 0


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
