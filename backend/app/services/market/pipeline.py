import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.entity import Entity, EntityMention, EntityType
from app.models.risk_signal import RiskCategory, RiskSignal, Severity
from app.models.sentiment import SentimentScore
from app.schemas.llm_output import MarketAnalysisResult
from app.services.llm.client import OllamaClient
from app.services.market.embeddings import EmbeddingService
from app.services.parsers.chunker import chunk_text

logger = logging.getLogger(__name__)

PROMPT_PATH = Path("ml/prompts/market_analysis.txt")


class MarketIntelligencePipeline:
    def __init__(self, session: Session, llm_client: OllamaClient):
        self.session = session
        self.llm = llm_client
        self.embedding_service = EmbeddingService()

    def process(self, document: Document) -> None:
        logger.info(f"Processing market document: {document.id} - {document.title}")

        text = document.raw_text
        if len(text) > 12000:
            text = text[:12000]

        prompt_template = PROMPT_PATH.read_text()
        prompt = prompt_template.format(document_text=text)

        result = self.llm.extract_structured(prompt, MarketAnalysisResult)

        document.summary = result.summary
        self._store_sentiment(document, result)
        self._store_entities(document, result)
        self._store_risk_signals(document, result)
        self._generate_embeddings(document)

        self.session.flush()
        logger.info(f"Market analysis complete for document {document.id}")

    def _store_sentiment(self, document: Document, result: MarketAnalysisResult) -> None:
        sentiment = SentimentScore(
            document_id=document.id,
            score=result.overall_sentiment.score,
            confidence=result.overall_sentiment.confidence,
            model_used=self.llm.model,
            key_phrases={"phrases": result.overall_sentiment.key_phrases},
        )

        if result.entities:
            sectors = {e.sector for e in result.entities if e.sector}
            if sectors:
                sentiment.sector = next(iter(sectors))

        self.session.add(sentiment)

    def _store_entities(self, document: Document, result: MarketAnalysisResult) -> None:
        type_map = {
            "company": EntityType.COMPANY,
            "institution": EntityType.INSTITUTION,
            "person": EntityType.PERSON,
            "sector": EntityType.SECTOR,
        }

        for extracted in result.entities:
            entity = (
                self.session.query(Entity)
                .filter(Entity.name == extracted.canonical_name)
                .first()
            )

            if not entity:
                entity = Entity(
                    name=extracted.canonical_name,
                    entity_type=type_map.get(extracted.entity_type, EntityType.COMPANY),
                    aliases=[extracted.name] if extracted.name != extracted.canonical_name else None,
                    sector=extracted.sector,
                )
                self.session.add(entity)
                self.session.flush()

            mention = EntityMention(
                document_id=document.id,
                entity_id=entity.id,
                context_snippet=extracted.context[:500],
                sentiment_score=extracted.sentiment,
            )
            self.session.add(mention)

    def _store_risk_signals(self, document: Document, result: MarketAnalysisResult) -> None:
        category_map = {
            "credit": RiskCategory.CREDIT,
            "market": RiskCategory.MARKET,
            "regulatory": RiskCategory.REGULATORY,
            "operational": RiskCategory.OPERATIONAL,
            "liquidity": RiskCategory.LIQUIDITY,
            "fx": RiskCategory.FX,
        }
        severity_map = {
            "low": Severity.LOW,
            "medium": Severity.MEDIUM,
            "high": Severity.HIGH,
            "critical": Severity.CRITICAL,
        }

        for signal in result.risk_signals:
            risk = RiskSignal(
                document_id=document.id,
                text=signal.text,
                category=category_map.get(signal.category, RiskCategory.MARKET),
                severity=severity_map.get(signal.severity, Severity.MEDIUM),
            )
            self.session.add(risk)

    def _generate_embeddings(self, document: Document) -> None:
        chunks = chunk_text(document.raw_text)
        self.embedding_service.store_embeddings_sync(
            self.session, document.id, chunks
        )
