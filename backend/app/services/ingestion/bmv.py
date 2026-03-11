"""Scraper for BMV (Bolsa Mexicana de Valores) XBRL filings.

Targets quarterly financial reports from major Mexican listed companies.
Data is available from the BMV XBRL portal.
"""

import logging
from datetime import datetime

import httpx

from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.services.ingestion.base import BaseScraper
from app.services.parsers.xbrl_parser import XBRLParser

logger = logging.getLogger(__name__)

BMV_XBRL_BASE = "https://www.bmv.com.mx"

TRACKED_ISSUERS = [
    "BIMBO", "FEMSA", "AMX", "GFNORTE", "WALMEX",
    "CEMEX", "TLEVISA", "ARCA", "ALFA", "GRUMA",
    "LIVEPOL", "CUERVO", "ALSEA", "BOLSA", "GENTERA",
]


class BMVScraper(BaseScraper):
    def __init__(self, session):
        super().__init__(session)
        self.xbrl_parser = XBRLParser()

    def scrape(self) -> list[Document]:
        """Scrape XBRL filings from BMV portal.

        Note: The BMV portal requires specific session handling.
        This scraper provides the structure; actual URLs may need
        adjustment based on the portal's current API structure.
        """
        docs = []

        for issuer in TRACKED_ISSUERS:
            try:
                doc = self._fetch_latest_filing(issuer)
                if doc:
                    docs.append(doc)
            except Exception as e:
                logger.warning(f"Failed to fetch {issuer} filing: {e}")

        logger.info(f"Scraped {len(docs)} BMV filings")
        return docs

    def _fetch_latest_filing(self, issuer: str) -> Document | None:
        """Attempt to fetch the latest quarterly filing for an issuer."""
        url = f"{BMV_XBRL_BASE}/docs-pub/informeAnual/{issuer}"

        if self._document_exists(url):
            return None

        try:
            response = httpx.get(url, timeout=30.0, follow_redirects=True)
            if response.status_code != 200:
                return None

            content_type = response.headers.get("content-type", "")
            if "xml" in content_type or "xbrl" in content_type:
                financials = self.xbrl_parser.extract_financials(response.content)
                text = self.xbrl_parser.to_text_summary(financials)
            else:
                text = f"Financial filing for {issuer} - Raw content available"

            if len(text) < 20:
                return None

            doc = Document(
                source=DocumentSource.BMV,
                module=DocumentModule.MARKET,
                doc_type="quarterly_filing",
                title=f"{issuer} - Latest Financial Filing",
                raw_text=text,
                url=url,
                publication_date=datetime.now(),
                processing_status=ProcessingStatus.PENDING,
            )
            self.session.add(doc)
            self.session.flush()
            return doc

        except Exception as e:
            logger.warning(f"BMV fetch failed for {issuer}: {e}")
            return None
