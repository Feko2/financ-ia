"""Scraper for Mexican financial news via RSS feeds.

Targets:
  - El Economista (finance section)
  - El Financiero
  - Other Mexican business news RSS feeds
"""

import logging
from datetime import datetime
from email.utils import parsedate_to_datetime

import feedparser
import httpx

from app.models.document import Document, DocumentModule, DocumentSource, ProcessingStatus
from app.services.ingestion.base import BaseScraper
from app.services.parsers.html_parser import HTMLParser

logger = logging.getLogger(__name__)

RSS_FEEDS = [
    {
        "name": "El Economista - Finanzas",
        "url": "https://www.eleconomista.com.mx/rss/sectorfinanciero.xml",
        "doc_type": "news_article",
    },
    {
        "name": "El Economista - Mercados",
        "url": "https://www.eleconomista.com.mx/rss/mercados.xml",
        "doc_type": "news_article",
    },
    {
        "name": "El Economista - Economía",
        "url": "https://www.eleconomista.com.mx/rss/economia.xml",
        "doc_type": "news_article",
    },
]


class NewsScraper(BaseScraper):
    def __init__(self, session):
        super().__init__(session)
        self.html_parser = HTMLParser()

    def scrape(self) -> list[Document]:
        all_docs = []
        for feed_config in RSS_FEEDS:
            docs = self._scrape_feed(feed_config)
            all_docs.extend(docs)
        logger.info(f"Scraped {len(all_docs)} news articles total")
        return all_docs

    def _scrape_feed(self, feed_config: dict) -> list[Document]:
        docs = []
        try:
            feed = feedparser.parse(feed_config["url"])

            for entry in feed.entries[:15]:
                url = entry.get("link", "")
                if not url or self._document_exists(url):
                    continue

                title = entry.get("title", "").strip()
                if not title:
                    continue

                pub_date = None
                if "published" in entry:
                    try:
                        pub_date = parsedate_to_datetime(entry["published"])
                    except Exception:
                        pass

                description = entry.get("summary", entry.get("description", ""))

                text = self._fetch_article_text(url)
                if not text or len(text) < 100:
                    text = self.html_parser.extract_text(description) if description else ""

                if len(text) < 50:
                    continue

                doc = Document(
                    source=DocumentSource.NEWS,
                    module=DocumentModule.MARKET,
                    doc_type=feed_config["doc_type"],
                    title=title[:500],
                    raw_text=text,
                    url=url,
                    publication_date=pub_date or datetime.now(),
                    processing_status=ProcessingStatus.PENDING,
                )
                self.session.add(doc)
                self.session.flush()
                docs.append(doc)

        except Exception as e:
            logger.error(f"Feed scrape failed for {feed_config['name']}: {e}")

        return docs

    def _fetch_article_text(self, url: str) -> str:
        """Try to fetch and parse the full article text."""
        try:
            response = httpx.get(url, timeout=15.0, follow_redirects=True)
            if response.status_code == 200:
                article = self.html_parser.extract_article(response.text)
                return article["text"]
        except Exception as e:
            logger.debug(f"Could not fetch article {url}: {e}")
        return ""
