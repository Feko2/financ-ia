import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DocumentSource(str, enum.Enum):
    BANXICO = "banxico"
    CNBV = "cnbv"
    BMV = "bmv"
    NEWS = "news"
    DOF = "dof"


class DocumentModule(str, enum.Enum):
    MARKET = "market"
    REGULATORY = "regulatory"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


def _enum_values(enum_cls):
    return [e.value for e in enum_cls]


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[DocumentSource] = mapped_column(
        Enum(DocumentSource, values_callable=_enum_values), index=True
    )
    module: Mapped[DocumentModule] = mapped_column(
        Enum(DocumentModule, values_callable=_enum_values), index=True
    )
    doc_type: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(500))
    raw_text: Mapped[str] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    publication_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus, values_callable=_enum_values), default=ProcessingStatus.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    embeddings: Mapped[list["DocumentEmbedding"]] = relationship(back_populates="document")  # noqa: F821
    sentiment_scores: Mapped[list["SentimentScore"]] = relationship(back_populates="document")  # noqa: F821
    entity_mentions: Mapped[list["EntityMention"]] = relationship(back_populates="document")  # noqa: F821
    risk_signals: Mapped[list["RiskSignal"]] = relationship(back_populates="document")  # noqa: F821
    obligations: Mapped[list["Obligation"]] = relationship(back_populates="document")  # noqa: F821
