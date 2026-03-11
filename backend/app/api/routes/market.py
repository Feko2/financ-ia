from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import DbSession
from app.models.document import Document, DocumentModule
from app.models.entity import Entity, EntityMention
from app.models.risk_signal import RiskSignal
from app.models.sentiment import SentimentScore
from app.schemas.market import (
    EntityMentionResponse,
    EntitySummary,
    MarketOverview,
    RiskSignalResponse,
    SectorHeatmapEntry,
    SentimentResponse,
    SentimentTimeline,
)

router = APIRouter()


@router.get("/overview", response_model=MarketOverview)
async def market_overview(db: DbSession):
    total_docs = (
        await db.execute(
            select(func.count(Document.id)).where(Document.module == DocumentModule.MARKET)
        )
    ).scalar_one()

    avg_sent = (
        await db.execute(select(func.avg(SentimentScore.score)))
    ).scalar_one()

    risk_count = (
        await db.execute(select(func.count(RiskSignal.id)))
    ).scalar_one()

    # Top entities by mention count
    top_entities_q = (
        select(
            Entity.id,
            Entity.name,
            Entity.entity_type,
            Entity.sector,
            func.count(EntityMention.id).label("mention_count"),
            func.avg(EntityMention.sentiment_score).label("avg_sentiment"),
        )
        .join(EntityMention, Entity.id == EntityMention.entity_id)
        .group_by(Entity.id)
        .order_by(func.count(EntityMention.id).desc())
        .limit(10)
    )
    top_entities_result = (await db.execute(top_entities_q)).all()
    top_entities = [
        EntitySummary(
            entity_id=r.id,
            name=r.name,
            entity_type=r.entity_type.value if hasattr(r.entity_type, "value") else r.entity_type,
            sector=r.sector,
            mention_count=r.mention_count,
            avg_sentiment=float(r.avg_sentiment) if r.avg_sentiment else None,
        )
        for r in top_entities_result
    ]

    # Sector heatmap
    sector_q = (
        select(
            SentimentScore.sector,
            func.avg(SentimentScore.score).label("avg_sentiment"),
            func.count(SentimentScore.id).label("doc_count"),
        )
        .where(SentimentScore.sector.isnot(None))
        .group_by(SentimentScore.sector)
    )
    sector_result = (await db.execute(sector_q)).all()
    sector_heatmap = [
        SectorHeatmapEntry(
            sector=r.sector,
            avg_sentiment=float(r.avg_sentiment),
            doc_count=r.doc_count,
            trend=0.0,
        )
        for r in sector_result
    ]

    # Recent risk signals
    risk_q = (
        select(RiskSignal, Document.title)
        .join(Document, RiskSignal.document_id == Document.id)
        .order_by(RiskSignal.created_at.desc())
        .limit(10)
    )
    risk_result = (await db.execute(risk_q)).all()
    recent_risks = [
        RiskSignalResponse(
            id=r.RiskSignal.id,
            document_id=r.RiskSignal.document_id,
            document_title=r.title,
            text=r.RiskSignal.text,
            category=r.RiskSignal.category.value,
            severity=r.RiskSignal.severity.value,
            created_at=r.RiskSignal.created_at,
        )
        for r in risk_result
    ]

    return MarketOverview(
        total_documents=total_docs,
        avg_sentiment=float(avg_sent) if avg_sent else None,
        risk_signal_count=risk_count,
        top_entities=top_entities,
        sector_heatmap=sector_heatmap,
        sentiment_timeline=[],
        recent_risk_signals=recent_risks,
    )


@router.get("/sentiment", response_model=list[SentimentResponse])
async def list_sentiment(
    db: DbSession,
    sector: str | None = None,
    limit: int = Query(50, ge=1, le=200),
):
    query = (
        select(SentimentScore, Document.title)
        .join(Document, SentimentScore.document_id == Document.id)
        .order_by(SentimentScore.created_at.desc())
        .limit(limit)
    )
    if sector:
        query = query.where(SentimentScore.sector == sector)

    result = (await db.execute(query)).all()
    return [
        SentimentResponse(
            id=r.SentimentScore.id,
            document_id=r.SentimentScore.document_id,
            document_title=r.title,
            sector=r.SentimentScore.sector,
            score=r.SentimentScore.score,
            confidence=r.SentimentScore.confidence,
            model_used=r.SentimentScore.model_used,
            key_phrases=r.SentimentScore.key_phrases,
            created_at=r.SentimentScore.created_at,
        )
        for r in result
    ]


@router.get("/entities", response_model=list[EntitySummary])
async def list_entities(
    db: DbSession,
    entity_type: str | None = None,
    limit: int = Query(20, ge=1, le=100),
):
    query = (
        select(
            Entity.id,
            Entity.name,
            Entity.entity_type,
            Entity.sector,
            func.count(EntityMention.id).label("mention_count"),
            func.avg(EntityMention.sentiment_score).label("avg_sentiment"),
        )
        .join(EntityMention, Entity.id == EntityMention.entity_id)
        .group_by(Entity.id)
        .order_by(func.count(EntityMention.id).desc())
        .limit(limit)
    )
    if entity_type:
        query = query.where(Entity.entity_type == entity_type)

    result = (await db.execute(query)).all()
    return [
        EntitySummary(
            entity_id=r.id,
            name=r.name,
            entity_type=r.entity_type.value if hasattr(r.entity_type, "value") else r.entity_type,
            sector=r.sector,
            mention_count=r.mention_count,
            avg_sentiment=float(r.avg_sentiment) if r.avg_sentiment else None,
        )
        for r in result
    ]


@router.get("/entities/{entity_id}/mentions", response_model=list[EntityMentionResponse])
async def list_entity_mentions(
    db: DbSession,
    entity_id: int,
    limit: int = Query(50, ge=1, le=200),
):
    query = (
        select(EntityMention, Entity.name, Entity.entity_type, Document.title)
        .join(Entity, EntityMention.entity_id == Entity.id)
        .join(Document, EntityMention.document_id == Document.id)
        .where(EntityMention.entity_id == entity_id)
        .order_by(EntityMention.created_at.desc())
        .limit(limit)
    )
    result = (await db.execute(query)).all()
    return [
        EntityMentionResponse(
            id=r.EntityMention.id,
            document_id=r.EntityMention.document_id,
            entity_name=r.name,
            entity_type=r.entity_type.value if hasattr(r.entity_type, "value") else r.entity_type,
            document_title=r.title,
            context_snippet=r.EntityMention.context_snippet,
            sentiment_score=r.EntityMention.sentiment_score,
            created_at=r.EntityMention.created_at,
        )
        for r in result
    ]


@router.get("/risks", response_model=list[RiskSignalResponse])
async def list_risk_signals(
    db: DbSession,
    category: str | None = None,
    severity: str | None = None,
    limit: int = Query(50, ge=1, le=200),
):
    query = (
        select(RiskSignal, Document.title)
        .join(Document, RiskSignal.document_id == Document.id)
        .order_by(RiskSignal.created_at.desc())
        .limit(limit)
    )
    if category:
        query = query.where(RiskSignal.category == category)
    if severity:
        query = query.where(RiskSignal.severity == severity)

    result = (await db.execute(query)).all()
    return [
        RiskSignalResponse(
            id=r.RiskSignal.id,
            document_id=r.RiskSignal.document_id,
            document_title=r.title,
            text=r.RiskSignal.text,
            category=r.RiskSignal.category.value,
            severity=r.RiskSignal.severity.value,
            created_at=r.RiskSignal.created_at,
        )
        for r in result
    ]
