"""Initial schema with all core tables

Revision ID: 001
Revises:
Create Date: 2026-03-09
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.Enum("banxico", "cnbv", "bmv", "news", "dof", name="documentsource"), nullable=False),
        sa.Column("module", sa.Enum("market", "regulatory", name="documentmodule"), nullable=False),
        sa.Column("doc_type", sa.String(100), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("publication_date", sa.DateTime(), nullable=True),
        sa.Column(
            "processing_status",
            sa.Enum("pending", "processing", "completed", "failed", name="processingstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_source", "documents", ["source"])
    op.create_index("ix_documents_module", "documents", ["module"])
    op.create_index("ix_documents_publication_date", "documents", ["publication_date"])

    op.create_table(
        "entities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(300), nullable=False, unique=True),
        sa.Column(
            "entity_type",
            sa.Enum("company", "institution", "person", "sector", name="entitytype"),
            nullable=False,
        ),
        sa.Column("aliases", sa.ARRAY(sa.String()), nullable=True),
        sa.Column("sector", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_entities_name", "entities", ["name"])
    op.create_index("ix_entities_entity_type", "entities", ["entity_type"])
    op.create_index("ix_entities_sector", "entities", ["sector"])

    op.create_table(
        "embeddings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(1024)),
    )
    op.create_index("ix_embeddings_document_id", "embeddings", ["document_id"])

    op.create_table(
        "sentiment_scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_id", sa.Integer(), sa.ForeignKey("entities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("sector", sa.String(100), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.0"),
        sa.Column("model_used", sa.String(100), nullable=False),
        sa.Column("key_phrases", sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_sentiment_scores_document_id", "sentiment_scores", ["document_id"])
    op.create_index("ix_sentiment_scores_sector", "sentiment_scores", ["sector"])

    op.create_table(
        "entity_mentions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_id", sa.Integer(), sa.ForeignKey("entities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("context_snippet", sa.Text(), nullable=False),
        sa.Column("sentiment_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_entity_mentions_document_id", "entity_mentions", ["document_id"])
    op.create_index("ix_entity_mentions_entity_id", "entity_mentions", ["entity_id"])

    op.create_table(
        "risk_signals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_id", sa.Integer(), sa.ForeignKey("entities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "category",
            sa.Enum("credit", "market", "regulatory", "operational", "liquidity", "fx", name="riskcategory"),
            nullable=False,
        ),
        sa.Column(
            "severity",
            sa.Enum("low", "medium", "high", "critical", name="severity"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_risk_signals_document_id", "risk_signals", ["document_id"])
    op.create_index("ix_risk_signals_category", "risk_signals", ["category"])
    op.create_index("ix_risk_signals_severity", "risk_signals", ["severity"])

    op.create_table(
        "obligations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "obligation_type",
            sa.Enum("reporting", "prohibition", "requirement", "disclosure", "governance", name="obligationtype"),
            nullable=False,
        ),
        sa.Column("affected_entity_type", sa.String(200), nullable=False),
        sa.Column("deadline", sa.String(200), nullable=True),
        sa.Column("frequency", sa.String(100), nullable=True),
        sa.Column("severity", sa.String(50), server_default="medium"),
        sa.Column(
            "status",
            sa.Enum("active", "superseded", "revoked", name="obligationstatus"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_obligations_document_id", "obligations", ["document_id"])
    op.create_index("ix_obligations_obligation_type", "obligations", ["obligation_type"])
    op.create_index("ix_obligations_affected_entity_type", "obligations", ["affected_entity_type"])

    op.create_table(
        "regulatory_changes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("change_summary", sa.Text(), nullable=False),
        sa.Column("new_obligations", sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column("removed_obligations", sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column("modified_obligations", sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_regulatory_changes_document_id", "regulatory_changes", ["document_id"])


def downgrade() -> None:
    op.drop_table("regulatory_changes")
    op.drop_table("obligations")
    op.drop_table("risk_signals")
    op.drop_table("entity_mentions")
    op.drop_table("sentiment_scores")
    op.drop_table("embeddings")
    op.drop_table("entities")
    op.drop_table("documents")

    for name in [
        "documentsource", "documentmodule", "processingstatus", "entitytype",
        "riskcategory", "severity", "obligationtype", "obligationstatus",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {name}")
    op.execute("DROP EXTENSION IF EXISTS vector")
