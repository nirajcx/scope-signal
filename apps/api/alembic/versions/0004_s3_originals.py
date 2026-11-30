"""Release staged file bytes after a successful S3 write."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.alter_column("evidence_files", "content", nullable=True)


def downgrade() -> None:
    # PostgreSQL rejects this change if an original is already stored only in S3.
    op.alter_column("evidence_files", "content", nullable=False)
