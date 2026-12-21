# Optimization report model
import secrets
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.price_drop_alert import PriceDropAlert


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
    public_share_token: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    leads: Mapped[list["Lead"]] = relationship(
        "Lead", back_populates="report", cascade="all, delete-orphan"
    )
    price_drop_alerts: Mapped[list["PriceDropAlert"]] = relationship(
        "PriceDropAlert", back_populates="report", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_optimization_reports_created_at", "created_at"),
        Index("ix_optimization_reports_monthly_savings", "monthly_savings"),
        Index("ix_optimization_reports_public_share_token", "public_share_token"),
    )

    def __repr__(self) -> str:
        return f"<OptimizationReport(id={self.id}, title={self.title!r})>"

    def generate_share_token(self) -> str:
        """Generate an unpredictable, URL-safe public share token."""
        token = secrets.token_urlsafe(32)
        self.public_share_token = token
        self.is_public = True
        return token

    def disable_public_sharing(self) -> None:
        """Disable public sharing and clear the share token."""
        self.is_public = False
        self.public_share_token = None
