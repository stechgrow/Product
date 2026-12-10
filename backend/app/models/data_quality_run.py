
import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DataQualityRun(Base):
    __tablename__ = "data_quality_runs"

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

    status: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    summary: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    dataset: Mapped["Dataset"] = relationship(
        back_populates="data_quality_runs"
    )

    issues: Mapped[list["DataQualityIssue"]] = relationship(
        back_populates="quality_run",
        cascade="all, delete-orphan"
    )
