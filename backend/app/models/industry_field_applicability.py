
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class IndustryFieldApplicability(Base):
    __tablename__ = "industry_field_applicability"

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

    sub_sector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_sectors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    applicability: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    field: Mapped["StandardField"] = relationship(
        back_populates="applicability"
    )

    sub_sector: Mapped["SubSector"] = relationship()
