
import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPIFormulaVersion(Base):
    __tablename__ = "kpi_formula_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    kpi_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kpi_registry.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    formula_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    effective_to: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    kpi: Mapped["KPI"] = relationship(
        back_populates="formula_versions"
    )
