
"""update user and dataset ownership

Revision ID: bdc0f4e87946
Revises: 490712ca75d8
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "bdc0f4e87946"
down_revision: Union[str, Sequence[str], None] = "490712ca75d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove old tables. They are empty.
    op.drop_table("datasets")
    op.drop_table("users")

    # Updated users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true()
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    # Updated datasets table
    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sub_sector_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_object_key", sa.String(500), nullable=False),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_datasets_organization_id",
            ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["sub_sector_id"],
            ["sub_sectors.id"],
            name="fk_datasets_sub_sector_id"
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_datasets_organization_created",
        "datasets",
        ["organization_id", "created_at"],
        unique=False
    )

    # Organization membership
    op.create_table(
        "organization_members",
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'analyst', 'viewer')",
            name="valid_organization_member_role"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_organization_members_organization_id",
            ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_organization_members_user_id",
            ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("organization_id", "user_id"),
    )


def downgrade() -> None:
    op.drop_table("organization_members")
    op.drop_index(
        "ix_datasets_organization_created",
        table_name="datasets"
    )
    op.drop_table("datasets")
    op.drop_table("users")

    # Restore the original users table.
    op.create_table(
        "users",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False
        ),
        sa.Column("user_email", sa.String(255), nullable=False),
        sa.Column("user_password", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("user_email"),
    )

    # Restore the original datasets table.
    op.create_table(
        "datasets",
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_name", sa.String(255), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column(
            "file_format",
            sa.String(20),
            server_default="csv",
            nullable=False
        ),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("row_count", sa.BigInteger(), nullable=True),
        sa.Column("columns_metadata", postgresql.JSONB(), nullable=True),
        sa.Column(
            "upload_status",
            sa.String(20),
            server_default="pending",
            nullable=False
        ),
        sa.Column(
            "processing_status",
            sa.String(20),
            server_default="pending",
            nullable=False
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        ),
        sa.CheckConstraint(
            "upload_status IN ('pending', 'uploading', 'completed', 'failed')",
            name="valid_upload_status"
        ),
        sa.CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'failed')",
            name="valid_processing_status"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="datasets_user_id_fkey",
            ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("dataset_id"),
    )

    op.create_index(
        "ix_datasets_user_id",
        "datasets",
        ["user_id"],
        unique=False
    )
