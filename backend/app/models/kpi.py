
import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPI(Base):
    __tablename__ = "kpi_registry"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    kpi_code: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    kpi_name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    category: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    unit: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    formula_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    availability_rule: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    library_version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    sub_sector_applicability: Mapped[list["KPISubSectorApplicability"]] = relationship(
        back_populates="kpi",
        cascade="all, delete-orphan"
    )

    field_dependencies: Mapped[list["KPIFieldDependency"]] = relationship(
        back_populates="kpi",
        cascade="all, delete-orphan"
    )

    formula_versions: Mapped[list["KPIFormulaVersion"]] = relationship(
        back_populates="kpi",
        cascade="all, delete-orphan"
    )

    results: Mapped[list["KPIResult"]] = relationship(
        back_populates="kpi"
    )
