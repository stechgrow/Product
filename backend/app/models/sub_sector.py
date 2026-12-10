
import uuid

from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class SubSector(Base):
    __tablename__ = "sub_sectors"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    industry_group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("industry_groups.id"),
        nullable=False
    )

    code: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    industry_group: Mapped["IndustryGroup"] = relationship(
        back_populates="sub_sectors"
    )

    organizations: Mapped[list["Organization"]] = relationship(
        back_populates="sub_sector"
    )

    datasets: Mapped[list["Dataset"]] = relationship(
        back_populates="sub_sector"
    )
