
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPICalculationRun(Base):
    __tablename__ = "kpi_calculation_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    engine_version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    organization: Mapped["Organization"] = relationship()

    dataset: Mapped["Dataset"] = relationship()

    results: Mapped[list["KPIResult"]] = relationship(
        back_populates="calculation_run",
        cascade="all, delete-orphan"
    )
