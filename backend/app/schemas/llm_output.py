"""Pydantic schemas for LLM structured output.

These schemas are passed to Ollama's JSON mode to enforce structured extraction results.
"""

from pydantic import BaseModel, Field


class ExtractedSentiment(BaseModel):
    score: float = Field(ge=-1.0, le=1.0, description="Sentiment score from -1 (very negative) to 1 (very positive)")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in the score")
    key_phrases: list[str] = Field(description="Phrases that most influenced the sentiment score")
    reasoning: str = Field(description="Brief explanation of why this sentiment was assigned")


class ExtractedEntity(BaseModel):
    name: str = Field(description="Entity name as it appears in the text")
    canonical_name: str = Field(description="Standardized entity name")
    entity_type: str = Field(description="One of: company, institution, person, sector")
    sector: str | None = Field(default=None, description="Sector if applicable")
    context: str = Field(description="Surrounding context where entity was mentioned")
    sentiment: float | None = Field(default=None, ge=-1.0, le=1.0, description="Sentiment toward this entity in context")


class ExtractedRiskSignal(BaseModel):
    text: str = Field(description="The risk-indicating phrase or sentence")
    category: str = Field(description="One of: credit, market, regulatory, operational, liquidity, fx")
    severity: str = Field(description="One of: low, medium, high, critical")
    affected_entity: str | None = Field(default=None, description="Entity affected by this risk")


class ExtractedObligation(BaseModel):
    text: str = Field(description="The obligation text extracted from the regulation")
    obligation_type: str = Field(description="One of: reporting, prohibition, requirement, disclosure, governance")
    affected_entity_type: str = Field(description="Type of entity this obligation applies to")
    deadline: str | None = Field(default=None, description="Deadline if mentioned")
    frequency: str | None = Field(default=None, description="Reporting frequency if applicable")
    severity: str = Field(default="medium", description="One of: low, medium, high, critical")


class MarketAnalysisResult(BaseModel):
    summary: str = Field(description="Plain-language summary of the document")
    overall_sentiment: ExtractedSentiment
    entities: list[ExtractedEntity] = Field(default_factory=list)
    risk_signals: list[ExtractedRiskSignal] = Field(default_factory=list)
    topics: list[str] = Field(description="Key financial topics discussed")


class RegulatoryAnalysisResult(BaseModel):
    summary: str = Field(description="Plain-language summary of the regulation")
    obligations: list[ExtractedObligation] = Field(default_factory=list)
    affected_entity_types: list[str] = Field(description="Types of entities affected")
    key_changes: list[str] = Field(default_factory=list, description="Notable changes from previous versions")
