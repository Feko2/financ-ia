"""Scraper for CNBV (Comisión Nacional Bancaria y de Valores) regulatory documents.

Targets:
  - Disposiciones de carácter general
  - Circulares
  - Regulatory reports
  - Fintech normatividad
"""

import logging
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.services.ingestion.base import BaseScraper
from app.services.parsers.html_parser import HTMLParser
from app.services.parsers.pdf_parser import PDFParser

logger = logging.getLogger(__name__)

CNBV_SOURCES = [
    {
        "name": "CNBV Fintech Normatividad",
        "url": "https://www.cnbv.gob.mx/SECTORES-SUPERVISADOS/Fintech/Paginas/NORMATIVIDAD-FINTECH.aspx",
        "doc_type": "fintech_regulation",
    },
    {
        "name": "CNBV Reportes de Análisis",
        "url": "https://www.gob.mx/cnbv/documentos/reportes-de-analisis",
        "doc_type": "analysis_report",
    },
    {
        "name": "CNBV Información Relevante",
        "url": "https://www.gob.mx/cnbv/acciones-y-programas/informacion-relevante-cnbv",
        "doc_type": "regulatory_notice",
    },
]


class CNBVScraper(BaseScraper):
    def __init__(self, session):
        super().__init__(session)
        self.html_parser = HTMLParser()
        self.pdf_parser = PDFParser()

    def scrape(self) -> list[Document]:
        all_docs = []
        for source in CNBV_SOURCES:
            docs = self._scrape_source(source)
            all_docs.extend(docs)
        logger.info(f"Scraped {len(all_docs)} CNBV documents")
        return all_docs

    def _scrape_source(self, source_config: dict) -> list[Document]:
        docs = []
        try:
            response = httpx.get(source_config["url"], timeout=30.0, follow_redirects=True)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")

            links = soup.select("a[href$='.pdf'], a[href*='documento'], a[href*='circular']")
            for link in links[:10]:
                href = link.get("href", "")
                if not href:
                    continue

                url = href if href.startswith("http") else f"https://www.gob.mx{href}"

                if self._document_exists(url):
                    continue

                title = link.get_text(strip=True)
                if not title or len(title) < 5:
                    title = source_config["name"]

                text = self._fetch_document_text(url)
                if not text or len(text) < 100:
                    continue

                doc = Document(
                    source=DocumentSource.CNBV,
                    module=DocumentModule.REGULATORY,
                    doc_type=source_config["doc_type"],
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
            logger.error(f"CNBV scrape failed for {source_config['name']}: {e}")

        return docs

    def _fetch_document_text(self, url: str) -> str:
        """Fetch and extract text from a CNBV document (PDF or HTML)."""
        try:
            response = httpx.get(url, timeout=30.0, follow_redirects=True)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")

            if "pdf" in content_type or url.endswith(".pdf"):
                return self.pdf_parser.extract_text(response.content)
            else:
                article = self.html_parser.extract_article(response.text)
                return article["text"]

        except Exception as e:
            logger.warning(f"Failed to fetch CNBV document {url}: {e}")
            return ""
