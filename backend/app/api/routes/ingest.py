from fastapi import APIRouter

from app.workers.tasks import ingest_source, process_document

router = APIRouter()

VALID_SOURCES = ["banxico", "cnbv", "bmv", "news", "dof"]


@router.post("/trigger/{source}")
async def trigger_ingestion(source: str):
    if source not in VALID_SOURCES:
        return {"error": f"Invalid source. Must be one of: {VALID_SOURCES}"}
    ingest_source.delay(source)
    return {"status": "queued", "source": source}


@router.post("/trigger-all")
async def trigger_all_ingestion():
    for source in VALID_SOURCES:
        ingest_source.delay(source)
    return {"status": "queued", "sources": VALID_SOURCES}


@router.post("/reprocess/{document_id}")
async def reprocess(document_id: int):
    process_document.delay(document_id)
    return {"status": "queued", "document_id": document_id}
