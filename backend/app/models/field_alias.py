
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class FieldAlias(Base):
    __tablename__ = "field_aliases"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    field_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("standard_fields.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    alias_text: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    normalized_alias: Mapped[str] = mapped_column(
        String,
        nullable=False,
        index=True
    )

    industry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("industry_groups.id", ondelete="CASCADE"),
        nullable=True
    )

    sub_sector_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id", ondelete="CASCADE"),
        nullable=True
    )

    field: Mapped["StandardField"] = relationship(
        back_populates="aliases"
    )
