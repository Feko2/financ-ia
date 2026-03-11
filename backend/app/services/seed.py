"""Seed the database with sample documents for development and demo."""

import json
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus

logger = logging.getLogger(__name__)

SEEDS_DIR = Path("data/seeds")


def seed_documents(session: Session) -> list[Document]:
    """Load sample documents from seed files into the database."""
    docs = []

    for seed_file in SEEDS_DIR.glob("*.json"):
        logger.info(f"Loading seed file: {seed_file}")
        data = json.loads(seed_file.read_text())

        for item in data:
            existing = session.query(Document).filter(Document.url == item["url"]).first()
            if existing:
                continue

            pub_date = None
            if item.get("publication_date"):
                pub_date = datetime.fromisoformat(item["publication_date"])

            doc = Document(
                source=DocumentSource(item["source"]),
                module=DocumentModule(item["module"]),
                doc_type=item["doc_type"],
                title=item["title"],
                raw_text=item["raw_text"],
                url=item.get("url"),
                publication_date=pub_date,
                processing_status=ProcessingStatus.PENDING,
            )
            session.add(doc)
            docs.append(doc)

    session.flush()
    logger.info(f"Seeded {len(docs)} documents")
    return docs
