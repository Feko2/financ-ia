import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.obligation import Obligation, ObligationStatus, ObligationType
from app.schemas.llm_output import RegulatoryAnalysisResult
from app.services.llm.client import OllamaClient
from app.services.market.embeddings import EmbeddingService
from app.services.parsers.chunker import chunk_text
from app.services.regulatory.deadline_extractor import extract_deadlines_from_text

logger = logging.getLogger(__name__)

PROMPT_PATH = Path("ml/prompts/regulatory_analysis.txt")


class RegulatoryIntelligencePipeline:
    def __init__(self, session: Session, llm_client: OllamaClient):
        self.session = session
        self.llm = llm_client
        self.embedding_service = EmbeddingService()

    def process(self, document: Document) -> None:
        logger.info(f"Processing regulatory document: {document.id} - {document.title}")

        text = document.raw_text
        if len(text) > 12000:
            text = text[:12000]

        prompt_template = PROMPT_PATH.read_text()
        prompt = prompt_template.format(document_text=text)

        result = self.llm.extract_structured(prompt, RegulatoryAnalysisResult)

        document.summary = result.summary
        self._store_obligations(document, result)
        self._generate_embeddings(document)

        self.session.flush()
        logger.info(f"Regulatory analysis complete for document {document.id}")

    def _store_obligations(self, document: Document, result: RegulatoryAnalysisResult) -> None:
        type_map = {
            "reporting": ObligationType.REPORTING,
            "prohibition": ObligationType.PROHIBITION,
            "requirement": ObligationType.REQUIREMENT,
            "disclosure": ObligationType.DISCLOSURE,
            "governance": ObligationType.GOVERNANCE,
        }

        for extracted in result.obligations:
            rule_deadlines = extract_deadlines_from_text(extracted.text)
            deadline = extracted.deadline or (rule_deadlines[0] if rule_deadlines else None)

            obligation = Obligation(
                document_id=document.id,
                text=extracted.text,
                obligation_type=type_map.get(extracted.obligation_type, ObligationType.REQUIREMENT),
                affected_entity_type=extracted.affected_entity_type,
                deadline=deadline,
                frequency=extracted.frequency,
                severity=extracted.severity,
                status=ObligationStatus.ACTIVE,
            )
            self.session.add(obligation)

    def _generate_embeddings(self, document: Document) -> None:
        chunks = chunk_text(document.raw_text)
        self.embedding_service.store_embeddings_sync(
            self.session, document.id, chunks
        )
