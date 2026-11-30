"""Add embedding progress fields, evidence_chunks, and project_chat_messages."""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.add_column(
        "evidence_files",
        sa.Column(
            "embedding_status",
            sa.Text(),
            nullable=False,
            server_default="pending",
        ),
    )
    op.add_column(
        "evidence_files",
        sa.Column(
            "embedding_progress",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "evidence_files",
        sa.Column(
            "chunk_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "evidence_files",
        sa.Column("embedding_error", sa.Text(), nullable=True),
    )

    vector_type = Vector(768) if is_pg else sa.JSON()
    op.create_table(
        "evidence_chunks",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Text(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "file_id",
            sa.Text(),
            sa.ForeignKey("evidence_files.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("source_id", sa.Text(), nullable=True),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("embedding", vector_type, nullable=True),
        sa.Column("created_at", sa.Text(), nullable=False),
    )
    op.create_index("ix_evidence_chunks_project_id", "evidence_chunks", ["project_id"])
    op.create_index("ix_evidence_chunks_file_id", "evidence_chunks", ["file_id"])
    if is_pg:
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_evidence_chunks_embedding_hnsw "
            "ON evidence_chunks USING hnsw (embedding vector_cosine_ops)"
        )

    op.create_table(
        "project_chat_messages",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Text(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Text(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_project_chat_messages_project_id",
        "project_chat_messages",
        ["project_id"],
    )
    op.create_index(
        "ix_project_chat_messages_user_id",
        "project_chat_messages",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_table("project_chat_messages")
    op.drop_table("evidence_chunks")
    op.drop_column("evidence_files", "embedding_error")
    op.drop_column("evidence_files", "chunk_count")
    op.drop_column("evidence_files", "embedding_progress")
    op.drop_column("evidence_files", "embedding_status")
