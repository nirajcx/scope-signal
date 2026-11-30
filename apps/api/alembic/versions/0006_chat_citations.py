"""Add citations and project_id to chat_messages."""

import sqlalchemy as sa

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.add_column(
        "chat_messages",
        sa.Column(
            "citations",
            sa.JSON(),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "chat_messages",
        sa.Column("project_id", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("chat_messages", "project_id")
    op.drop_column("chat_messages", "citations")
