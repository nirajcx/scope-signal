"""Store original evidence files with their project."""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "evidence_files",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "project_id", sa.Text(), sa.ForeignKey("projects.id"), nullable=False
        ),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("uploaded_at", sa.Text(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
    )
    op.create_index("ix_evidence_files_project_id", "evidence_files", ["project_id"])


def downgrade() -> None:
    op.drop_table("evidence_files")
