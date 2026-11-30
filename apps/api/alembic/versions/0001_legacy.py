"""Adopt the original snapshot and account tables."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("""CREATE EXTENSION IF NOT EXISTS vector""")
    op.execute("""CREATE TABLE IF NOT EXISTS fixture_snapshots (
	case_id TEXT NOT NULL, 
	project_id TEXT NOT NULL, 
	snapshot_id TEXT NOT NULL, 
	payload JSONB NOT NULL, 
	PRIMARY KEY (case_id), 
	UNIQUE (project_id, snapshot_id), 
	CHECK (payload ?& ARRAY['case_id', 'project_id', 'snapshot_id']), 
	CHECK (case_id = payload->>'case_id' AND project_id = payload->>'project_id' AND snapshot_id = payload->>'snapshot_id')
)""")
    op.execute("""CREATE TABLE IF NOT EXISTS revoked_tokens (
	jti TEXT NOT NULL, 
	revoked_at TEXT NOT NULL, 
	PRIMARY KEY (jti)
)""")
    op.execute("""CREATE TABLE IF NOT EXISTS users (
	user_id TEXT NOT NULL, 
	tenant_id TEXT NOT NULL, 
	email TEXT NOT NULL, 
	password_hash TEXT NOT NULL, 
	first_name TEXT NOT NULL, 
	last_name TEXT NOT NULL, 
	gender TEXT NOT NULL, 
	age INTEGER NOT NULL, 
	created_at TEXT NOT NULL, 
	PRIMARY KEY (user_id)
)""")
    op.execute("""CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)""")
    op.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS ix_users_tenant_id ON users (tenant_id)"""
    )
    op.execute("""CREATE TABLE IF NOT EXISTS chats (
	chat_id TEXT NOT NULL, 
	user_id TEXT NOT NULL, 
	tenant_id TEXT NOT NULL, 
	title TEXT NOT NULL, 
	created_at TEXT NOT NULL, 
	PRIMARY KEY (chat_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX IF NOT EXISTS ix_chats_tenant_id ON chats (tenant_id)""")
    op.execute("""CREATE INDEX IF NOT EXISTS ix_chats_user_id ON chats (user_id)""")
    op.execute("""CREATE TABLE IF NOT EXISTS chat_messages (
	message_id TEXT NOT NULL, 
	chat_id TEXT NOT NULL, 
	role TEXT NOT NULL, 
	content TEXT NOT NULL, 
	created_at TEXT NOT NULL, 
	PRIMARY KEY (message_id), 
	FOREIGN KEY(chat_id) REFERENCES chats (chat_id) ON DELETE CASCADE
)""")
    op.execute(
        """CREATE INDEX IF NOT EXISTS ix_chat_messages_chat_id ON chat_messages (chat_id)"""
    )


def downgrade() -> None:
    raise RuntimeError("Restore a backup to roll back this data-bearing revision.")
