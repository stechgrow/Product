
from uuid import UUID

from sqlalchemy import ForeignKey, String, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class OrganizationMember(Base):
    __tablename__ = "organization_members"

    organization_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    organization: Mapped["Organization"] = relationship(
        back_populates="members"
    )

    user: Mapped["User"] = relationship(
        back_populates="organization_members"
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('owner', 'admin', 'analyst', 'viewer')",
            name="valid_organization_member_role"
        ),
    )
