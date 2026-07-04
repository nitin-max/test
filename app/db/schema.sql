-- MigrateMANO engagement-side schema (Aurora PostgresSQL >= 16.3)
-- UC-01 writes `engagement` and `workload`. Other tables are created empty
-- so later iterations (UC-02..UC-11) have a stable schema. pgvector/corpus
-- tables are created by the RAG iteration, not here.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS engagement (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    architect   TEXT NOT NULL,                 -- Cognito sub in Phase 2; dev value now
    status      TEXT NOT NULL DEFAULT 'ingested',
    synthetic   BOOLEAN NOT NULL,              -- always TRUE post-ingest (E1 rejects others)
    source_ref  TEXT,                          -- object ref of the raw uploaded bundle
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS workload (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    engagement_id UUID NOT NULL REFERENCES engagement(id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    type          TEXT NOT NULL,               -- raw inventory type, NOT a telco class yet
    raw_ref       TEXT,                        -- pointer into stored inventory
    notes_ref     TEXT,                        -- nullable
    gaps          JSONB NOT NULL DEFAULT '[]'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_workload_engagement ON workload(engagement_id);

-- ---- Empty tables for later iterations (schema only) -----------------------
CREATE TABLE IF NOT EXISTS classification (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workload_id UUID NOT NULL REFERENCES workload(id) ON DELETE CASCADE,
    telco_class TEXT, confidence DOUBLE PRECISION, corpus_citation TEXT
);
CREATE TABLE IF NOT EXISTS dependency_edge (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    engagement_id UUID NOT NULL REFERENCES engagement(id) ON DELETE CASCADE,
    from_workload UUID, to_workload UUID, source TEXT
);
CREATE TABLE IF NOT EXISTS mapping (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workload_id UUID NOT NULL REFERENCES workload(id) ON DELETE CASCADE,
    aws_constructs JSONB, wave INT, rationale TEXT, recalled_from TEXT
);
CREATE TABLE IF NOT EXISTS gate_decision (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    engagement_id UUID NOT NULL REFERENCES engagement(id) ON DELETE CASCADE,
    stage TEXT, verdict TEXT, notes TEXT, architect TEXT,
    ts TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS design_package (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    engagement_id UUID NOT NULL REFERENCES engagement(id) ON DELETE CASCADE,
    version INT NOT NULL DEFAULT 1, contents_ref TEXT
);