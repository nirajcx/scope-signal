"""Private projects, versioned reviews and task delivery."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        """ALTER TABLE users ADD COLUMN session_version INTEGER DEFAULT 0 NOT NULL"""
    )
    op.execute("""CREATE TABLE projects (
	id TEXT NOT NULL, 
	name TEXT NOT NULL, 
	owner_id TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES users (user_id)
)""")
    op.execute("""CREATE TABLE project_members (
	project_id TEXT NOT NULL, 
	user_id TEXT NOT NULL, 
	PRIMARY KEY (project_id, user_id), 
	FOREIGN KEY(project_id) REFERENCES projects (id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id)
)""")
    op.execute("""CREATE TABLE project_sources (
	id TEXT NOT NULL, 
	project_id TEXT NOT NULL, 
	document_id TEXT NOT NULL, 
	version TEXT NOT NULL, 
	reference TEXT NOT NULL, 
	archived BOOLEAN DEFAULT false NOT NULL,
    source JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (project_id, document_id, version, reference), 
	FOREIGN KEY(project_id) REFERENCES projects (id)
)""")
    op.execute(
        """CREATE INDEX ix_project_sources_project_id ON project_sources (project_id)"""
    )
    op.execute("""CREATE TABLE reviews (
	id TEXT NOT NULL, 
	project_id TEXT NOT NULL, 
	title TEXT NOT NULL, 
	request TEXT NOT NULL, 
	revision INTEGER NOT NULL, 
	state TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(project_id) REFERENCES projects (id)
)""")
    op.execute("""CREATE INDEX ix_reviews_project_id ON reviews (project_id)""")
    op.execute("""CREATE TABLE approved_tasks (
	review_id TEXT NOT NULL, 
	revision INTEGER NOT NULL, 
	kind TEXT NOT NULL, 
	delivery TEXT NOT NULL, 
	PRIMARY KEY (review_id), 
	FOREIGN KEY(review_id) REFERENCES reviews (id)
)""")
    op.execute("""CREATE TABLE review_revisions (
	review_id TEXT NOT NULL, 
	revision INTEGER NOT NULL, 
	available_ids JSON NOT NULL,
    evidence_ids JSON NOT NULL, 
	decision TEXT NOT NULL, 
	rationale TEXT NOT NULL, 
	author_id TEXT NOT NULL, 
	created_at TEXT NOT NULL, 
	expires_at TEXT NOT NULL, 
	resolved_by TEXT, 
	resolved_at TEXT, 
	outcome TEXT, 
	PRIMARY KEY (review_id, revision), 
	FOREIGN KEY(review_id) REFERENCES reviews (id), 
	FOREIGN KEY(author_id) REFERENCES users (user_id), 
	FOREIGN KEY(resolved_by) REFERENCES users (user_id)
)""")


def downgrade() -> None:
    raise RuntimeError("Restore a backup to roll back this data-bearing revision.")
