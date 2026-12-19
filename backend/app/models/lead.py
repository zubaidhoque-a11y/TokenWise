# Lead model
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Lead(Base):
    """Email lead capture associated with an optimization report."""

    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("optimization_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email_sent: Mapped[bool] = mapped_column(default=False, nullable=False)
    email_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    report: Mapped["OptimizationReport"] = relationship(
        "OptimizationReport", back_populates="leads"
    )

    __table_args__ = (
        Index("ix_leads_email_created_at", "email", "created_at"),
        Index("ix_leads_report_id", "report_id"),
    )

    def __repr__(self) -> str:
        return f"<Lead(id={self.id}, email={self.email!r}, report_id={self.report_id})>"
