import logging
import re

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class HTMLParser:
    NOISE_TAGS = ["script", "style", "nav", "footer", "header", "aside", "form"]

    def extract_text(self, html: str) -> str:
        """Extract clean text from HTML content."""
        soup = BeautifulSoup(html, "lxml")

        for tag in soup(self.NOISE_TAGS):
            tag.decompose()

        text = soup.get_text(separator="\n")
        return self._clean_text(text)

    def extract_article(self, html: str) -> dict:
        """Extract article content with metadata."""
        soup = BeautifulSoup(html, "lxml")

        for tag in soup(self.NOISE_TAGS):
            tag.decompose()

        title = ""
        title_tag = soup.find("h1") or soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)

        article = soup.find("article")
        if article:
            body = article.get_text(separator="\n")
        else:
            main = soup.find("main") or soup.find("div", class_=re.compile(r"content|article|body"))
            if main:
                body = main.get_text(separator="\n")
            else:
                body = soup.get_text(separator="\n")

        return {
            "title": title,
            "text": self._clean_text(body),
        }

    def _clean_text(self, text: str) -> str:
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                cleaned.append(line)
        text = "\n".join(cleaned)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
