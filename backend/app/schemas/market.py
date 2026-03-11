from datetime import datetime

from pydantic import BaseModel


class SentimentResponse(BaseModel):
    id: int
    document_id: int
    document_title: str | None = None
    entity_name: str | None = None
    sector: str | None = None
    score: float
    confidence: float
    model_used: str
    key_phrases: dict | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SentimentTimeline(BaseModel):
    date: str
    avg_score: float
    count: int


class SectorHeatmapEntry(BaseModel):
    sector: str
    avg_sentiment: float
    doc_count: int
    trend: float


class EntityMentionResponse(BaseModel):
    id: int
    document_id: int
    entity_name: str
    entity_type: str
    document_title: str
    context_snippet: str
    sentiment_score: float | None
    created_at: datetime

    model_config = {"from_attributes": True}


class EntitySummary(BaseModel):
    entity_id: int
    name: str
    entity_type: str
    sector: str | None
    mention_count: int
    avg_sentiment: float | None


class RiskSignalResponse(BaseModel):
    id: int
    document_id: int
    document_title: str | None = None
    entity_name: str | None = None
    text: str
    category: str
    severity: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MarketOverview(BaseModel):
    total_documents: int
    avg_sentiment: float | None
    risk_signal_count: int
    top_entities: list[EntitySummary]
    sector_heatmap: list[SectorHeatmapEntry]
    sentiment_timeline: list[SentimentTimeline]
    recent_risk_signals: list[RiskSignalResponse]
