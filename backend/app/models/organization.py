
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    industry_group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("industry_groups.id"),
        nullable=False
    )

    sub_sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id"),
        nullable=False
    )

    country_code: Mapped[str] = mapped_column(
        String(2),
        nullable=False
    )

    default_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False
    )

    timezone: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    industry_group: Mapped["IndustryGroup"] = relationship(
        back_populates="organizations"
    )

    sub_sector: Mapped["SubSector"] = relationship(
        back_populates="organizations"
    )

    members: Mapped[list["OrganizationMember"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan"
    )

    datasets: Mapped[list["Dataset"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan"
    )
    subscriptions = relationship(
        "Subscription", back_populates="organization"
    )
    integrations = relationship(
        "Integration", back_populates="organization"
    )
    audit_logs = relationship(
        "AuditLog", back_populates="organization"
    )
    