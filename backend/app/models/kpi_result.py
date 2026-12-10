
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import String, Date, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPIResult(Base):
    __tablename__ = "kpi_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    calculation_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kpi_calculation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    kpi_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kpi_registry.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    period_start: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    period_end: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    numeric_value: Mapped[Decimal | None] = mapped_column(
        Numeric,
        nullable=True
    )

    unit: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    reason_code: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    lineage: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    calculation_run: Mapped["KPICalculationRun"] = relationship(
        back_populates="results"
    )

    kpi: Mapped["KPI"] = relationship(
        back_populates="results"
    )
