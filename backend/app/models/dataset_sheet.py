
import uuid

from sqlalchemy import String, Integer, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DatasetSheet(Base):
    __tablename__ = "dataset_sheets"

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

    sheet_name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    sheet_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    header_row_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    is_selected: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    dataset: Mapped["Dataset"] = relationship(
        back_populates="sheets"
    )

    columns: Mapped[list["DatasetColumn"]] = relationship(
        back_populates="sheet",
        cascade="all, delete-orphan"
    )
