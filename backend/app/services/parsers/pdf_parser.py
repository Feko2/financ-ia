import logging
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PDFParser:
    def extract_text(self, source: str | Path | bytes) -> str:
        """Extract text from a PDF file path or bytes."""
        try:
            if isinstance(source, bytes):
                doc = fitz.open(stream=source, filetype="pdf")
            else:
                doc = fitz.open(str(source))

            pages = []
            for page in doc:
                pages.append(page.get_text("text"))

            doc.close()
            text = "\n\n".join(pages)
            return self._clean_text(text)
        except Exception as e:
            logger.error(f"PDF parsing failed: {e}")
            raise

    def extract_text_by_page(self, source: str | Path | bytes) -> list[str]:
        """Extract text page by page."""
        if isinstance(source, bytes):
            doc = fitz.open(stream=source, filetype="pdf")
        else:
            doc = fitz.open(str(source))

        pages = []
        for page in doc:
            pages.append(self._clean_text(page.get_text("text")))

        doc.close()
        return pages

    def _clean_text(self, text: str) -> str:
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            line = line.strip()
            if line:
                cleaned.append(line)
        return "\n".join(cleaned)
