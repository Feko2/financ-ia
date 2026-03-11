"""Scraper for Diario Oficial de la Federación (DOF) financial regulatory publications.

Targets financial and fintech regulatory publications from dof.gob.mx.
"""

import logging
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.services.ingestion.base import BaseScraper
from app.services.parsers.html_parser import HTMLParser

logger = logging.getLogger(__name__)

DOF_BASE = "https://www.dof.gob.mx"
DOF_SEARCH_TERMS = [
    "instituciones de tecnología financiera",
    "comisión nacional bancaria",
    "banco de méxico circular",
    "disposiciones financieras",
]


class DOFScraper(BaseScraper):
    def __init__(self, session):
        super().__init__(session)
        self.html_parser = HTMLParser()

    def scrape(self) -> list[Document]:
        all_docs = []
        for term in DOF_SEARCH_TERMS:
            docs = self._search_and_scrape(term)
            all_docs.extend(docs)
        logger.info(f"Scraped {len(all_docs)} DOF documents")
        return all_docs

    def _search_and_scrape(self, search_term: str) -> list[Document]:
        docs = []
        try:
            response = httpx.get(
                f"{DOF_BASE}/index.php",
                params={"q": search_term, "type": "nota"},
                timeout=30.0,
                follow_redirects=True,
            )
            if response.status_code != 200:
                return docs

            soup = BeautifulSoup(response.text, "lxml")
            result_links = soup.select("a[href*='nota_detalle']")

            for link in result_links[:5]:
                href = link.get("href", "")
                url = href if href.startswith("http") else f"{DOF_BASE}/{href}"

                if self._document_exists(url):
                    continue

                title = link.get_text(strip=True)
                if not title or len(title) < 10:
                    continue

                try:
                    page_resp = httpx.get(url, timeout=30.0, follow_redirects=True)
                    article = self.html_parser.extract_article(page_resp.text)
                    text = article["text"]

                    if len(text) < 100:
                        continue

                    doc = Document(
                        source=DocumentSource.DOF,
                        module=DocumentModule.REGULATORY,
                        doc_type="official_publication",
                        title=title[:500],
                        raw_text=text,
                        url=url,
                        publication_date=datetime.now(),
                        processing_status=ProcessingStatus.PENDING,
                    )
                    self.session.add(doc)
                    self.session.flush()
                    docs.append(doc)

                except Exception as e:
                    logger.warning(f"Failed to fetch DOF article {url}: {e}")

        except Exception as e:
            logger.error(f"DOF search failed for '{search_term}': {e}")

        return docs
