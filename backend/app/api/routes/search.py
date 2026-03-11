from pathlib import Path

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas.search import RAGRequest, RAGResponse, SearchRequest, SearchResponse, SearchResult
from app.services.llm.client import OllamaClient
from app.services.market.embeddings import EmbeddingService

RAG_PROMPT_PATH = Path("ml/prompts/rag_answer.txt")

router = APIRouter()


@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(db: DbSession, request: SearchRequest):
    embedding_service = EmbeddingService()
    results = await embedding_service.search(db, request.query, request.module, request.limit)

    return SearchResponse(
        query=request.query,
        results=results,
        total=len(results),
    )


@router.post("/ask", response_model=RAGResponse)
async def ask_question(db: DbSession, request: RAGRequest):
    embedding_service = EmbeddingService()
    results = await embedding_service.search(db, request.question, request.module, limit=5)

    context = "\n\n---\n\n".join(
        f"Source: {r.document_title} ({r.source})\n{r.chunk_text}" for r in results
    )

    prompt_template = RAG_PROMPT_PATH.read_text()
    prompt = prompt_template.format(context=context, question=request.question)

    llm = OllamaClient()
    answer = await llm.agenerate(prompt)

    return RAGResponse(
        question=request.question,
        answer=answer,
        sources=results,
    )
