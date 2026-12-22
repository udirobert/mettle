CREATE TABLE IF NOT EXISTS mettle_ysql_audit_decisions (
        decision_key      TEXT PRIMARY KEY,
        evidence_hash     TEXT NOT NULL,
        owner_scope       TEXT NOT NULL,
        scenario_id       TEXT NOT NULL,
        counterpart_key   TEXT NOT NULL,
        agent             TEXT NOT NULL,
        agent_id          TEXT NOT NULL,
        conversation_id   TEXT NOT NULL,
        message_id        TEXT,
        input_summary     TEXT NOT NULL,
        output_summary    TEXT NOT NULL,
        reasoning_summary TEXT,
        citation_ids      JSONB NOT NULL,
        memory_ids        JSONB NOT NULL,
        artifact_hash     TEXT,
        artifact_refs     JSONB NOT NULL,
        operation_count   INTEGER NOT NULL,
        retrieval_count   INTEGER NOT NULL,
        memory_write_count INTEGER NOT NULL,
        artifact_write_count INTEGER NOT NULL,
        input_tokens      INTEGER NOT NULL,
        output_tokens     INTEGER NOT NULL,
        operation_summary JSONB NOT NULL,
        workflow_run_id   TEXT,
        workflow_stage    TEXT,
        meko_datapack_id  TEXT NOT NULL,
        traced_at         TIMESTAMPTZ,
        synced_at         TIMESTAMPTZ NOT NULL DEFAULT now()
    );

CREATE INDEX IF NOT EXISTS mettle_ysql_audit_decisions_scope_idx
        ON mettle_ysql_audit_decisions (owner_scope, scenario_id, counterpart_key, agent);

CREATE INDEX IF NOT EXISTS mettle_ysql_audit_decisions_artifact_idx
        ON mettle_ysql_audit_decisions (artifact_hash);

CREATE TABLE IF NOT EXISTS mettle_ysql_audit_events (
        event_key        TEXT PRIMARY KEY,
        evidence_hash    TEXT NOT NULL,
        owner_scope      TEXT NOT NULL,
        scenario_id      TEXT NOT NULL,
        counterpart_key  TEXT NOT NULL,
        event_type       TEXT NOT NULL,
        artifact_hash    TEXT,
        workflow_run_id  TEXT,
        workflow_stage   TEXT,
        related_decision_key TEXT,
        payload          JSONB NOT NULL,
        event_ts         TIMESTAMPTZ,
        synced_at        TIMESTAMPTZ NOT NULL DEFAULT now()
    );

CREATE INDEX IF NOT EXISTS mettle_ysql_audit_events_scope_idx
        ON mettle_ysql_audit_events (owner_scope, scenario_id, counterpart_key, event_type);

CREATE TABLE IF NOT EXISTS mettle_ysql_sync_runs (
        sync_id          TEXT PRIMARY KEY,
        owner_scope      TEXT NOT NULL,
        scenario_id      TEXT NOT NULL,
        counterpart_key  TEXT NOT NULL,
        meko_datapack_id TEXT NOT NULL,
        replay_turn_count INTEGER NOT NULL,
        inserted_decision_count INTEGER NOT NULL,
        existing_decision_count INTEGER NOT NULL,
        derived_event_count INTEGER NOT NULL,
        verification     JSONB NOT NULL,
        run_hash         TEXT NOT NULL,
        created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
    );
