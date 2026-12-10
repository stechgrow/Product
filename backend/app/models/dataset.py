
import uuid

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Index,
    func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )

    sub_sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id"),
        nullable=False
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    storage_object_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="uploaded"
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    organization: Mapped["Organization"] = relationship(
        back_populates="datasets"
    )

    sub_sector: Mapped["SubSector"] = relationship(
        back_populates="datasets"
    )

    __table_args__ = (
        Index("ix_datasets_organization_created", "organization_id", "created_at"),
    )

    sheets: Mapped[list["DatasetSheet"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan"
    )

    columns: Mapped[list["DatasetColumn"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan"
    )

    mapping_runs: Mapped[list["MappingRun"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan"
    )

    data_quality_runs: Mapped[list["DataQualityRun"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan"
    )

    normalized_records = relationship(
        "NormalizedRecord",
        back_populates="dataset",
        cascade="all, delete-orphan"
    )
