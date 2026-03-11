from datetime import datetime
from typing import Any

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


# --- Annotation schemas for the document viewer ---


class AnnotationSentiment(BaseModel):
    id: int
    score: float
    confidence: float
    sector: str | None
    key_phrases: list[str]
    model_used: str

    model_config = {"from_attributes": True}


class AnnotationEntity(BaseModel):
    id: int
    entity_name: str
    entity_type: str
    sector: str | None
    context_snippet: str
    sentiment_score: float | None

    model_config = {"from_attributes": True}


class AnnotationRiskSignal(BaseModel):
    id: int
    text: str
    category: str
    severity: str

    model_config = {"from_attributes": True}


class AnnotationObligation(BaseModel):
    id: int
    text: str
    obligation_type: str
    affected_entity_type: str
    deadline: str | None
    frequency: str | None
    severity: str

    model_config = {"from_attributes": True}


class DocumentAnnotations(BaseModel):
    sentiments: list[AnnotationSentiment]
    entities: list[AnnotationEntity]
    risk_signals: list[AnnotationRiskSignal]
    obligations: list[AnnotationObligation]
