"""Scraper for Banco de México publications.

Targets:
  - Press releases and monetary policy communications
  - Inflation reports
  - Financial stability reports
  - Monetary policy minutes

Data is fetched from Banxico's public website and SIE API.
"""

import logging
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from app.core.config import settings
from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.services.ingestion.base import BaseScraper
from app.services.parsers.html_parser import HTMLParser
from app.services.parsers.pdf_parser import PDFParser

logger = logging.getLogger(__name__)

BANXICO_PRESS_URL = "https://www.banxico.org.mx/publicaciones-y-prensa/comunicados-de-prensa"
BANXICO_SIE_API = "https://www.banxico.org.mx/SieAPIRest/service/v1"

ECONOMIC_INDICATORS = {
    "SF43718": "Tasa objetivo",
    "SF61745": "TIIE 28 días",
    "SF17908": "Tipo de cambio pesos por dólar E.U.A.",
    "SF46410": "INPC General",
}


class BanxicoScraper(BaseScraper):
    def __init__(self, session):
        super().__init__(session)
        self.html_parser = HTMLParser()
        self.pdf_parser = PDFParser()

    def scrape(self) -> list[Document]:
        new_docs = []
        new_docs.extend(self._scrape_press_releases())
        new_docs.extend(self._scrape_economic_indicators())
        return new_docs

    def _scrape_press_releases(self) -> list[Document]:
        """Scrape recent press releases from Banxico website."""
        docs = []
        try:
            response = httpx.get(BANXICO_PRESS_URL, timeout=30.0, follow_redirects=True)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")

            links = soup.select("a[href*='comunicados']")
            for link in links[:10]:
                href = link.get("href", "")
                if not href or self._document_exists(href):
                    continue

                title = link.get_text(strip=True)
                if not title or len(title) < 10:
                    continue

                url = href if href.startswith("http") else f"https://www.banxico.org.mx{href}"

                try:
                    page_resp = httpx.get(url, timeout=30.0, follow_redirects=True)
                    content_type = page_resp.headers.get("content-type", "")

                    if "pdf" in content_type:
                        text = self.pdf_parser.extract_text(page_resp.content)
                    else:
                        article = self.html_parser.extract_article(page_resp.text)
                        text = article["text"]
                        if article["title"]:
                            title = article["title"]

                    if len(text) < 100:
                        continue

                    doc = Document(
                        source=DocumentSource.BANXICO,
                        module=DocumentModule.MARKET,
                        doc_type="press_release",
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
                    logger.warning(f"Failed to fetch {url}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Banxico press scrape failed: {e}")

        logger.info(f"Scraped {len(docs)} press releases from Banxico")
        return docs

    def _scrape_economic_indicators(self) -> list[Document]:
        """Fetch key economic indicators from the SIE API."""
        if not settings.banxico_api_token:
            logger.info("No Banxico API token configured, skipping SIE indicators")
            return []

        docs = []
        series_ids = ",".join(ECONOMIC_INDICATORS.keys())

        try:
            response = httpx.get(
                f"{BANXICO_SIE_API}/series/{series_ids}/datos/oportuno",
                headers={"Bmx-Token": settings.banxico_api_token},
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

            lines = ["Banxico Economic Indicators (Latest Values)", ""]
            series_list = data.get("bmx", {}).get("series", [])
            for series in series_list:
                name = ECONOMIC_INDICATORS.get(series.get("idSerie", ""), series.get("titulo", ""))
                datos = series.get("datos", [])
                if datos:
                    latest = datos[-1]
                    lines.append(f"{name}: {latest.get('dato', 'N/A')} ({latest.get('fecha', '')})")

            text = "\n".join(lines)
            url = f"{BANXICO_SIE_API}/series/{series_ids}"

            if not self._document_exists(url):
                doc = Document(
                    source=DocumentSource.BANXICO,
                    module=DocumentModule.MARKET,
                    doc_type="economic_indicators",
                    title=f"Banxico Economic Indicators - {datetime.now().strftime('%Y-%m-%d')}",
                    raw_text=text,
                    url=url,
                    publication_date=datetime.now(),
                    processing_status=ProcessingStatus.PENDING,
                )
                self.session.add(doc)
                self.session.flush()
                docs.append(doc)

        except Exception as e:
            logger.error(f"Banxico SIE API scrape failed: {e}")

        return docs
