import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RiskCategory(str, enum.Enum):
    CREDIT = "credit"
    MARKET = "market"
    REGULATORY = "regulatory"
    OPERATIONAL = "operational"
    LIQUIDITY = "liquidity"
    FX = "fx"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskSignal(Base):
    __tablename__ = "risk_signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    entity_id: Mapped[int | None] = mapped_column(ForeignKey("entities.id", ondelete="SET NULL"), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    category: Mapped[RiskCategory] = mapped_column(
        Enum(RiskCategory, values_callable=lambda e: [x.value for x in e]), index=True
    )
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity, values_callable=lambda e: [x.value for x in e]), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    document: Mapped["Document"] = relationship(back_populates="risk_signals")  # noqa: F821
