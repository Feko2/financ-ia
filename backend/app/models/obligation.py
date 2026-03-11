import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ObligationType(str, enum.Enum):
    REPORTING = "reporting"
    PROHIBITION = "prohibition"
    REQUIREMENT = "requirement"
    DISCLOSURE = "disclosure"
    GOVERNANCE = "governance"


class ObligationStatus(str, enum.Enum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    REVOKED = "revoked"


class Obligation(Base):
    __tablename__ = "obligations"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    obligation_type: Mapped[ObligationType] = mapped_column(
        Enum(ObligationType, values_callable=lambda e: [x.value for x in e]), index=True
    )
    affected_entity_type: Mapped[str] = mapped_column(String(200), index=True)
    deadline: Mapped[str | None] = mapped_column(String(200), nullable=True)
    frequency: Mapped[str | None] = mapped_column(String(100), nullable=True)
    severity: Mapped[str] = mapped_column(String(50), default="medium")
    status: Mapped[ObligationStatus] = mapped_column(
        Enum(ObligationStatus, values_callable=lambda e: [x.value for x in e]),
        default=ObligationStatus.ACTIVE,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    document: Mapped["Document"] = relationship(back_populates="obligations")  # noqa: F821
