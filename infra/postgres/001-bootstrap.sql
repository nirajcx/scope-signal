CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE fixture_snapshots (
    case_id text PRIMARY KEY,
    project_id text NOT NULL,
    snapshot_id text NOT NULL,
    payload jsonb NOT NULL,
    UNIQUE (project_id, snapshot_id),
    CHECK (payload ?& ARRAY['case_id', 'project_id', 'snapshot_id']),
    CHECK (case_id = payload->>'case_id' AND project_id = payload->>'project_id'
           AND snapshot_id = payload->>'snapshot_id')
);
