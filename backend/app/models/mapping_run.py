import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class MappingRun(Base):
    __tablename__ = "mapping_runs"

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

    library_version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    algorithm_version: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    dataset: Mapped["Dataset"] = relationship(
        back_populates="mapping_runs"
    )

    column_mappings: Mapped[list["ColumnMapping"]] = relationship(
        back_populates="mapping_run",
        cascade="all, delete-orphan"
    )
