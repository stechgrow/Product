
import uuid

from sqlalchemy import String, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ColumnMapping(Base):
    __tablename__ = "column_mappings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    mapping_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("mapping_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dataset_column_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dataset_columns.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    field_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("standard_fields.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    match_method: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    validation_result: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    mapping_run: Mapped["MappingRun"] = relationship(
        back_populates="column_mappings"
    )

    dataset_column: Mapped["DatasetColumn"] = relationship(
        back_populates="mappings"
    )

    field: Mapped["StandardField | None"] = relationship()
