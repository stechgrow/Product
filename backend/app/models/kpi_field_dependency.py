
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPIFieldDependency(Base):
    __tablename__ = "kpi_field_dependencies"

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

    field_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("standard_fields.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    dependency_type: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    parameter_name: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    kpi: Mapped["KPI"] = relationship(
        back_populates="field_dependencies"
    )

    field: Mapped["StandardField"] = relationship()
