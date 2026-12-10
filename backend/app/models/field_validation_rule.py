
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class FieldValidationRule(Base):
    __tablename__ = "field_validation_rules"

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

    rule_code: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    rule_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    field: Mapped["StandardField"] = relationship(
        back_populates="validation_rules"
    )

    sub_sector: Mapped["SubSector"] = relationship()
