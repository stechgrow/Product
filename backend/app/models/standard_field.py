
import uuid

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class StandardField(Base):
    __tablename__ = "standard_fields"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    field_code: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    canonical_name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    scope: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    data_type: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    unit: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    category: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    library_version: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    aliases: Mapped[list["FieldAlias"]] = relationship(
        back_populates="field",
        cascade="all, delete-orphan"
    )

    applicability: Mapped[list["IndustryFieldApplicability"]] = relationship(
        back_populates="field",
        cascade="all, delete-orphan"
    )

    validation_rules: Mapped[list["FieldValidationRule"]] = relationship(
        back_populates="field",
        cascade="all, delete-orphan"
    )
