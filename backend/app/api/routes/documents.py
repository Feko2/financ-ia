from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.api.deps import DbSession
from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.schemas.document import (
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
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    detail = DocumentDetail.model_validate(doc)
    detail.sentiment_count = len(doc.sentiment_scores) if doc.sentiment_scores else 0
    detail.risk_signal_count = len(doc.risk_signals) if doc.risk_signals else 0
    detail.obligation_count = len(doc.obligations) if doc.obligations else 0
    detail.entity_mention_count = len(doc.entity_mentions) if doc.entity_mentions else 0
    return detail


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
