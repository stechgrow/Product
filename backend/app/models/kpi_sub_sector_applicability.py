
import uuid

from sqlalchemy import Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class KPISubSectorApplicability(Base):
    __tablename__ = "kpi_sub_sector_applicability"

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

    sub_sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    kpi: Mapped["KPI"] = relationship(
        back_populates="sub_sector_applicability"
    )

    sub_sector: Mapped["SubSector"] = relationship()
