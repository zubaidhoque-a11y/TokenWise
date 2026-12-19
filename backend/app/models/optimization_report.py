# Optimization report model
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class OptimizationReport(Base):
    """Stored optimization report snapshot."""

    __tablename__ = "optimization_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    workload_input: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    optimization_results: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    current_monthly_cost: Mapped[float] = mapped_column(nullable=False)
    optimized_monthly_cost: Mapped[float] = mapped_column(nullable=False)
    monthly_savings: Mapped[float] = mapped_column(nullable=False)
    annual_savings: Mapped[float] = mapped_column(nullable=False)
    savings_percentage: Mapped[Optional[float]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    leads: Mapped[list["Lead"]] = relationship(
        "Lead", back_populates="report", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_optimization_reports_created_at", "created_at"),
        Index("ix_optimization_reports_monthly_savings", "monthly_savings"),
    )

    def __repr__(self) -> str:
        return f"<OptimizationReport(id={self.id}, title={self.title!r})>"
