
import uuid

from sqlalchemy import String, Integer, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    quality_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_quality_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dataset_column_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dataset_columns.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    source_row_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    issue_code: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    quality_run: Mapped["DataQualityRun"] = relationship(
        back_populates="issues"
    )

    dataset_column: Mapped["DatasetColumn | None"] = relationship()
