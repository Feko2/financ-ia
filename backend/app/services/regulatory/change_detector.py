"""Regulatory change detection between document versions.

Compares two versions of a regulatory document and identifies
what obligations were added, removed, or modified.
"""

import difflib
import logging

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.regulatory_change import RegulatoryChange
from app.services.llm.client import OllamaClient

logger = logging.getLogger(__name__)

CHANGE_PROMPT = """You are a regulatory compliance expert. Compare the following two versions of a Mexican financial regulation document and identify what changed.

PREVIOUS VERSION:
---
{previous_text}
---

CURRENT VERSION:
---
{current_text}
---

Provide a clear summary of changes. Focus on:
1. New obligations or requirements added
2. Obligations that were removed or relaxed
3. Deadlines that changed
4. Entity scope changes (who the rule applies to)
5. Any other material changes

Write your summary in 3-5 sentences. Be specific about what changed."""


class ChangeDetector:
    def __init__(self, session: Session, llm_client: OllamaClient):
        self.session = session
        self.llm = llm_client

    def detect_changes(self, current_doc: Document, previous_doc: Document) -> RegulatoryChange:
        """Compare two document versions and store the detected changes."""
        diff_result = self._compute_diff(previous_doc.raw_text, current_doc.raw_text)
        change_summary = self._summarize_changes(previous_doc, current_doc)

        change = RegulatoryChange(
            document_id=current_doc.id,
            previous_document_id=previous_doc.id,
            change_summary=change_summary,
            new_obligations={"added_sections": diff_result["added"]},
            removed_obligations={"removed_sections": diff_result["removed"]},
            modified_obligations={"stats": diff_result["stats"]},
        )
        self.session.add(change)
        self.session.flush()

        logger.info(
            f"Detected changes between doc {previous_doc.id} and {current_doc.id}: "
            f"{diff_result['stats']['added_lines']} added, {diff_result['stats']['removed_lines']} removed"
        )
        return change

    def _compute_diff(self, old_text: str, new_text: str) -> dict:
        """Compute a structural diff between two document texts."""
        old_lines = old_text.splitlines()
        new_lines = new_text.splitlines()

        differ = difflib.unified_diff(old_lines, new_lines, lineterm="")

        added = []
        removed = []
        added_count = 0
        removed_count = 0

        for line in differ:
            if line.startswith("+") and not line.startswith("+++"):
                added.append(line[1:].strip())
                added_count += 1
            elif line.startswith("-") and not line.startswith("---"):
                removed.append(line[1:].strip())
                removed_count += 1

        added = [a for a in added if len(a) > 20][:20]
        removed = [r for r in removed if len(r) > 20][:20]

        return {
            "added": added,
            "removed": removed,
            "stats": {
                "added_lines": added_count,
                "removed_lines": removed_count,
                "similarity": difflib.SequenceMatcher(None, old_text, new_text).ratio(),
            },
        }

    def _summarize_changes(self, previous_doc: Document, current_doc: Document) -> str:
        """Use LLM to summarize the changes between two documents."""
        prev_text = previous_doc.raw_text[:6000]
        curr_text = current_doc.raw_text[:6000]

        prompt = CHANGE_PROMPT.format(previous_text=prev_text, current_text=curr_text)

        try:
            return self.llm.generate(prompt)
        except Exception as e:
            logger.warning(f"LLM change summary failed: {e}")
            return "Change detection completed. Manual review recommended."
