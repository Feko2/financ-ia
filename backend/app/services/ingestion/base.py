"""Base scraper interface for all data sources."""

import logging
from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.models.document import Document

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    def __init__(self, session: Session):
        self.session = session

    @abstractmethod
    def scrape(self) -> list[Document]:
        """Scrape the data source and return newly created Document records."""
        ...

    def _document_exists(self, url: str) -> bool:
        """Check if a document with this URL has already been ingested."""
        return (
            self.session.query(Document)
            .filter(Document.url == url)
            .first()
            is not None
        )
