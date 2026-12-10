
import uuid

from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DashboardTemplate(Base):
    __tablename__ = "dashboard_templates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    code: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    sub_sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    layout_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    sub_sector: Mapped["SubSector"] = relationship()

    dashboards: Mapped[list["Dashboard"]] = relationship(
        back_populates="template"
    )
