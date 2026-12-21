# Price Drop Alert model
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PriceDropAlert(Base):
    """Email alert signup for price-drop notifications associated with an optimization report."""

    __tablename__ = "price_drop_alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    report_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("optimization_reports.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    monthly_savings: Mapped[float] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    report: Mapped[Optional["OptimizationReport"]] = relationship(
        "OptimizationReport", back_populates="price_drop_alerts"
    )

    __table_args__ = (
        Index("ix_price_drop_alerts_email_created_at", "email", "created_at"),
        Index("ix_price_drop_alerts_report_id", "report_id"),
    )

    def __repr__(self) -> str:
        return f"<PriceDropAlert(id={self.id}, email={self.email!r}, report_id={self.report_id})>"
