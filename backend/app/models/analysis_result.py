
import uuid

from sqlalchemy import String, Text, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    analysis_code: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    result: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    job: Mapped["AnalysisJob"] = relationship(
        back_populates="results"
    )

    insights: Mapped[list["BusinessInsight"]] = relationship(
        back_populates="analysis_result",
        cascade="all, delete-orphan"
    )
