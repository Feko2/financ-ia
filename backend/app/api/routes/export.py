import csv
import io
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.deps import DbSession
from app.models.document import Document
from app.models.obligation import Obligation
from app.models.risk_signal import RiskSignal
from app.models.sentiment import SentimentScore

router = APIRouter()


@router.get("/obligations/csv")
async def export_obligations_csv(db: DbSession):
    query = (
        select(Obligation, Document.title)
        .join(Document, Obligation.document_id == Document.id)
        .order_by(Obligation.created_at.desc())
    )
    result = (await db.execute(query)).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id", "document_title", "obligation_type", "affected_entity_type",
        "deadline", "frequency", "severity", "status", "text",
    ])
    for r in result:
        writer.writerow([
            r.Obligation.id, r.title, r.Obligation.obligation_type.value,
            r.Obligation.affected_entity_type, r.Obligation.deadline,
            r.Obligation.frequency, r.Obligation.severity,
            r.Obligation.status.value, r.Obligation.text[:500],
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=obligations_export.csv"},
    )


@router.get("/risk-signals/csv")
async def export_risk_signals_csv(db: DbSession):
    query = (
        select(RiskSignal, Document.title)
        .join(Document, RiskSignal.document_id == Document.id)
        .order_by(RiskSignal.created_at.desc())
    )
    result = (await db.execute(query)).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "document_title", "category", "severity", "text", "created_at"])
    for r in result:
        writer.writerow([
            r.RiskSignal.id, r.title, r.RiskSignal.category.value,
            r.RiskSignal.severity.value, r.RiskSignal.text[:500],
            r.RiskSignal.created_at.isoformat(),
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=risk_signals_export.csv"},
    )


@router.get("/sentiment/json")
async def export_sentiment_json(db: DbSession):
    query = (
        select(SentimentScore, Document.title)
        .join(Document, SentimentScore.document_id == Document.id)
        .order_by(SentimentScore.created_at.desc())
    )
    result = (await db.execute(query)).all()

    data = [
        {
            "id": r.SentimentScore.id,
            "document_title": r.title,
            "score": r.SentimentScore.score,
            "confidence": r.SentimentScore.confidence,
            "sector": r.SentimentScore.sector,
            "model_used": r.SentimentScore.model_used,
            "created_at": r.SentimentScore.created_at.isoformat(),
        }
        for r in result
    ]

    output = json.dumps(data, indent=2, ensure_ascii=False)
    return StreamingResponse(
        iter([output]),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=sentiment_export.json"},
    )
