import logging

from pgvector.sqlalchemy import Vector
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document
from app.models.embedding import DocumentEmbedding
from app.schemas.search import SearchResult

logger = logging.getLogger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(settings.embedding_model)
    return _model


class EmbeddingService:
    def encode(self, texts: list[str]) -> list[list[float]]:
        model = _get_model()
        embeddings = model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def store_embeddings_sync(
        self, session: Session, document_id: int, chunks: list[str]
    ) -> None:
        if not chunks:
            return

        embeddings = self.encode(chunks)

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc_embedding = DocumentEmbedding(
                document_id=document_id,
                chunk_text=chunk,
                chunk_index=i,
                embedding=embedding,
            )
            session.add(doc_embedding)

        logger.info(f"Stored {len(chunks)} embeddings for document {document_id}")

    async def search(
        self,
        db: AsyncSession,
        query: str,
        module: str | None = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        query_embedding = self.encode([query])[0]

        sql = text("""
            SELECT
                e.document_id,
                d.title as document_title,
                e.chunk_text,
                1 - (e.embedding <=> :embedding::vector) as similarity,
                d.source,
                d.module
            FROM embeddings e
            JOIN documents d ON e.document_id = d.id
            WHERE (:module IS NULL OR d.module = :module)
            ORDER BY e.embedding <=> :embedding::vector
            LIMIT :limit
        """)

        result = await db.execute(
            sql,
            {
                "embedding": str(query_embedding),
                "module": module,
                "limit": limit,
            },
        )

        return [
            SearchResult(
                document_id=row.document_id,
                document_title=row.document_title,
                chunk_text=row.chunk_text,
                similarity=float(row.similarity),
                source=row.source,
                module=row.module,
            )
            for row in result
        ]
