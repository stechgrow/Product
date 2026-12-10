
import uuid

from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DatasetColumn(Base):
    __tablename__ = "dataset_columns"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    sheet_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dataset_sheets.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    source_column_name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    normalized_column_name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    inferred_data_type: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    sample_values: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True
    )

    dataset: Mapped["Dataset"] = relationship(
        back_populates="columns"
    )

    sheet: Mapped["DatasetSheet"] = relationship(
        back_populates="columns"
    )

    mappings: Mapped[list["ColumnMapping"]] = relationship(
        back_populates="dataset_column",
        cascade="all, delete-orphan"
    )

    feedback: Mapped[list["MappingFeedback"]] = relationship(
        back_populates="dataset_column",
        cascade="all, delete-orphan"
    )
