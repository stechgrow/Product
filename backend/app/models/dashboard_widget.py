
import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DashboardWidget(Base):
    __tablename__ = "dashboard_widgets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    dashboard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dashboards.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    widget_code: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    widget_type: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    kpi_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kpi_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    query_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    display_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    position_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    dashboard: Mapped["Dashboard"] = relationship(
        back_populates="widgets"
    )

    kpi: Mapped["KPI | None"] = relationship()
