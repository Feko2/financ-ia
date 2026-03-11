from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession
from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.models.entity import EntityMention
from app.schemas.document import (
    AnnotationEntity,
    AnnotationObligation,
    AnnotationRiskSignal,
    AnnotationSentiment,
    DocumentAnnotations,
    DocumentCreate,
    DocumentDetail,
    DocumentListResponse,
    DocumentResponse,
)
from app.workers.tasks import process_document

router = APIRouter()


@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    source: DocumentSource | None = None,
    module: DocumentModule | None = None,
    status: ProcessingStatus | None = None,
):
    query = select(Document).order_by(Document.publication_date.desc().nullslast())

    if source:
        query = query.where(Document.source == source)
    if module:
        query = query.where(Document.module == module)
    if status:
        query = query.where(Document.processing_status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d) for d in documents],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(db: DbSession, document_id: int):
    stmt = (
        select(Document)
        .where(Document.id == document_id)
        .options(
            selectinload(Document.sentiment_scores),
            selectinload(Document.entity_mentions),
            selectinload(Document.risk_signals),
            selectinload(Document.obligations),
        )
    )
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    detail = DocumentDetail.model_validate(doc)
    detail.sentiment_count = len(doc.sentiment_scores)
    detail.risk_signal_count = len(doc.risk_signals)
    detail.obligation_count = len(doc.obligations)
    detail.entity_mention_count = len(doc.entity_mentions)
    return detail


@router.get("/{document_id}/annotations", response_model=DocumentAnnotations)
async def get_document_annotations(db: DbSession, document_id: int):
    stmt = (
        select(Document)
        .where(Document.id == document_id)
        .options(
            selectinload(Document.sentiment_scores),
            selectinload(Document.entity_mentions).selectinload(EntityMention.entity),
            selectinload(Document.risk_signals),
            selectinload(Document.obligations),
        )
    )
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    sentiments = []
    for s in doc.sentiment_scores:
        raw_phrases = s.key_phrases or {}
        phrases = raw_phrases.get("phrases", []) if isinstance(raw_phrases, dict) else []
        sentiments.append(AnnotationSentiment(
            id=s.id,
            score=s.score,
            confidence=s.confidence,
            sector=s.sector,
            key_phrases=phrases,
            model_used=s.model_used,
        ))

    entities = []
    for m in doc.entity_mentions:
        entities.append(AnnotationEntity(
            id=m.id,
            entity_name=m.entity.name if m.entity else "Unknown",
            entity_type=m.entity.entity_type.value if m.entity else "unknown",
            sector=m.entity.sector if m.entity else None,
            context_snippet=m.context_snippet,
            sentiment_score=m.sentiment_score,
        ))

    risk_signals = [
        AnnotationRiskSignal(
            id=r.id,
            text=r.text,
            category=r.category.value,
            severity=r.severity.value,
        )
        for r in doc.risk_signals
    ]

    obligations = [
        AnnotationObligation(
            id=o.id,
            text=o.text,
            obligation_type=o.obligation_type.value,
            affected_entity_type=o.affected_entity_type,
            deadline=o.deadline,
            frequency=o.frequency,
            severity=o.severity,
        )
        for o in doc.obligations
    ]

    return DocumentAnnotations(
        sentiments=sentiments,
        entities=entities,
        risk_signals=risk_signals,
        obligations=obligations,
    )


@router.post("/", response_model=DocumentResponse, status_code=201)
async def create_document(db: DbSession, payload: DocumentCreate):
    doc = Document(**payload.model_dump())
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    process_document.delay(doc.id)
    return DocumentResponse.model_validate(doc)


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
async def reprocess_document(db: DbSession, document_id: int):
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.processing_status = ProcessingStatus.PENDING
    await db.flush()

    process_document.delay(doc.id)
    return DocumentResponse.model_validate(doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(db: DbSession, document_id: int):
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await db.delete(doc)
