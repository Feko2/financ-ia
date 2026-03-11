import logging

from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document, DocumentModule, ProcessingStatus
from app.services.llm.client import OllamaClient
from app.services.market.pipeline import MarketIntelligencePipeline
from app.services.regulatory.pipeline import RegulatoryIntelligencePipeline
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

sync_url = settings.database_url.replace("+asyncpg", "")
sync_engine = create_engine(sync_url)


def get_sync_session() -> Session:
    return Session(sync_engine)


@celery_app.task(bind=True, max_retries=3)
def process_document(self, document_id: int):
    """Main task: run the appropriate analysis pipeline on a document."""
    session = get_sync_session()
    try:
        doc = session.get(Document, document_id)
        if not doc:
            logger.error(f"Document {document_id} not found")
            return

        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(processing_status=ProcessingStatus.PROCESSING)
        )
        session.commit()

        llm_client = OllamaClient()

        if doc.module == DocumentModule.MARKET:
            pipeline = MarketIntelligencePipeline(session, llm_client)
            pipeline.process(doc)
        elif doc.module == DocumentModule.REGULATORY:
            pipeline = RegulatoryIntelligencePipeline(session, llm_client)
            pipeline.process(doc)

        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(processing_status=ProcessingStatus.COMPLETED)
        )
        session.commit()
        logger.info(f"Document {document_id} processed successfully")

    except Exception as exc:
        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(processing_status=ProcessingStatus.FAILED)
        )
        session.commit()
        logger.error(f"Document {document_id} failed: {exc}")
        raise self.retry(exc=exc, countdown=60)
    finally:
        session.close()


@celery_app.task
def ingest_source(source: str):
    """Trigger ingestion from a specific data source."""
    from app.services.ingestion.banxico import BanxicoScraper
    from app.services.ingestion.cnbv import CNBVScraper
    from app.services.ingestion.news import NewsScraper

    scrapers = {
        "banxico": BanxicoScraper,
        "cnbv": CNBVScraper,
        "news": NewsScraper,
    }

    scraper_class = scrapers.get(source)
    if not scraper_class:
        logger.error(f"Unknown source: {source}")
        return

    session = get_sync_session()
    try:
        scraper = scraper_class(session)
        new_docs = scraper.scrape()
        session.commit()

        for doc in new_docs:
            process_document.delay(doc.id)

        logger.info(f"Ingested {len(new_docs)} documents from {source}")
    finally:
        session.close()
