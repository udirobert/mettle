"""YugabyteDB/YSQL audit index for ContextCon evidence.

Meko remains the context and memory system of record. This module maintains a
small structured SQL index over the synthetic demo trace so auditors can use
YSQL joins, aggregates, and exact hash checks without treating SQL as a second
memory write path. It is deliberately owner-gated: ordinary Mettle user content
is not copied into a central audit database.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import UTC, datetime
from typing import Any

from .memory import normalize_owner_id

logger = logging.getLogger(__name__)

DEFAULT_AUDIT_OWNER = "c_contextcon_demo"

CONTEXTCON_VALIDATION_EVIDENCE = {
    "canonical_decisions": 12,
    "engine_version": "PostgreSQL 15.12-YB-2026.1.3.2-b0 on x86_64-pc-linux-gnu, compiled by clang "
    "version 21.1.1 (https://github.com/yugabyte/llvm-project.git "
    "efca861cc42178cc4c555d605b36c79d7d121cc1), 64-bit",
    "exact_hash_match": True,
    "json_artifact_hash": "c5d460d9ecec96cb0182cde5808188f342af563adda91409f643793d17378b51",
    "markdown_artifact_hash": "5cddf8f2e99f1b6a5214a08e33b8186e81f32bdcdc99cecf85fbb3b7b3012da6",
    "mismatched_evidence_hashes": 0,
    "missing_in_ysql": 0,
    "repository_path": "docs/contextcon-demo-episode/ysql/",
    "run_hash": "cf86ead416691fed2d361d04f41b4ada7f44b14b1da321fbe35966085024e85b",
    "source_replay_turns": 32,
    "sync_id": "0821e7e47c24f6672d2ca4fe476d8631",
}

DECISIONS_TABLE = "mettle_ysql_audit_decisions"
EVENTS_TABLE = "mettle_ysql_audit_events"
SYNC_TABLE = "mettle_ysql_sync_runs"

SCHEMA_STATEMENTS = [
    f"""
    CREATE TABLE IF NOT EXISTS {DECISIONS_TABLE} (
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
    )
    """,
    f"""
    CREATE INDEX IF NOT EXISTS mettle_ysql_audit_decisions_scope_idx
        ON {DECISIONS_TABLE} (owner_scope, scenario_id, counterpart_key, agent)
    """,
    f"""
    CREATE INDEX IF NOT EXISTS mettle_ysql_audit_decisions_artifact_idx
        ON {DECISIONS_TABLE} (artifact_hash)
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {EVENTS_TABLE} (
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
    )
    """,
    f"""
    CREATE INDEX IF NOT EXISTS mettle_ysql_audit_events_scope_idx
        ON {EVENTS_TABLE} (owner_scope, scenario_id, counterpart_key, event_type)
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SYNC_TABLE} (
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
    )
    """,
]


def validation_evidence_reference(
    *, owner_scope: str, scenario_id: str, counterpart_key: str
) -> dict[str, Any] | None:
    if (
        normalize_owner_id(owner_scope) == DEFAULT_AUDIT_OWNER
        and scenario_id == "salary-review"
        and counterpart_key == "dana-whitfield--meridianlabs"
    ):
        return dict(CONTEXTCON_VALIDATION_EVIDENCE)
    return None


def database_url() -> str | None:
    return (
        os.getenv("YSQL_AUDIT_DATABASE_URL", "").strip()
        or os.getenv("YUGABYTE_YSQL_URL", "").strip()
        or os.getenv("YBYSQL_AUDIT_DATABASE_URL", "").strip()
        or None
    )


def configured() -> bool:
    return bool(database_url())


def allowed_owner_scopes() -> set[str]:
    raw = os.getenv("YSQL_AUDIT_OWNER_IDS", DEFAULT_AUDIT_OWNER)
    owners = {
        owner
        for owner in (normalize_owner_id(part) for part in raw.split(","))
        if owner
    }
    return owners or {DEFAULT_AUDIT_OWNER}


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


def _clip(value: object, limit: int = 700) -> str:
    text = str(value or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _hash_payload(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _jsonb(value: Any) -> Any:
    try:
        from psycopg.types.json import Jsonb

        return Jsonb(value)
    except Exception:
        return json.dumps(value, sort_keys=True)


def _string_list(value: object, limit: int = 16) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value[:limit] if item]


def ensure_schema(conn: Any) -> None:
    for statement in SCHEMA_STATEMENTS:
        conn.execute(statement)


def _connect() -> Any | None:
    url = database_url()
    if not url:
        return None
    try:
        import psycopg

        return psycopg.connect(url, connect_timeout=8)
    except Exception:
        logger.warning("ysql audit database unavailable", exc_info=True)
        return None


def operation_summary(trace: object) -> list[dict[str, Any]]:
    operations = trace.get("operations") if isinstance(trace, dict) else []
    if not isinstance(operations, list):
        return []
    summary = []
    for operation in operations[:24]:
        if not isinstance(operation, dict):
            continue
        summary.append(
            {
                "tool": str(operation.get("tool") or ""),
                "kind": str(operation.get("kind") or ""),
                "status": str(operation.get("status") or ""),
                "artifact_hash": operation.get("artifact_hash"),
                "memory_ids": _string_list(operation.get("memory_ids"), limit=12),
                "input_tokens": int(operation.get("input_tokens") or 0),
                "output_tokens": int(operation.get("output_tokens") or 0),
            }
        )
    return summary


def decision_row(
    turn: dict[str, Any], *, datapack_id: str, owner_scope: str
) -> dict[str, Any] | None:
    if not isinstance(turn, dict):
        return None
    agent = str(turn.get("agent") or "")
    conversation_id = str(turn.get("conversation_id") or "")
    if not agent or not conversation_id:
        return None
    trace = (
        turn.get("decision_trace")
        if isinstance(turn.get("decision_trace"), dict)
        else {}
    )
    operations = trace.get("operations") if isinstance(trace, dict) else []
    operations = operations if isinstance(operations, list) else []
    citations = _string_list(turn.get("citation_ids"))
    memory_ids = _string_list(turn.get("memory_ids"))
    artifact_refs: list[str] = []
    if turn.get("artifact_hash"):
        artifact_refs.append(str(turn["artifact_hash"]))
    for operation in operations:
        if isinstance(operation, dict) and operation.get("artifact_hash"):
            artifact_refs.append(str(operation["artifact_hash"]))
    artifact_refs = list(dict.fromkeys(artifact_refs))[:12]
    input_tokens = sum(
        int(op.get("input_tokens") or 0)
        for op in operations
        if isinstance(op, dict) and op.get("kind") == "generation"
    )
    output_tokens = sum(
        int(op.get("output_tokens") or 0)
        for op in operations
        if isinstance(op, dict) and op.get("kind") == "generation"
    )
    retrieval_count = sum(
        1 for op in operations if isinstance(op, dict) and op.get("kind") == "retrieval"
    )
    memory_write_count = sum(
        1
        for op in operations
        if isinstance(op, dict) and op.get("kind") == "memory_write"
    )
    artifact_write_count = sum(
        1
        for op in operations
        if isinstance(op, dict) and op.get("kind") == "artifact_write"
    )
    op_summary = operation_summary(trace)
    message_id = str(turn.get("message_id") or "")
    stable_identity = "|".join(
        [
            datapack_id,
            conversation_id,
            message_id,
            agent,
            str(turn.get("ts") or ""),
            str(turn.get("input") or ""),
        ]
    )
    decision_key = hashlib.sha256(stable_identity.encode()).hexdigest()
    core = {
        "schema": "mettle.ysql_audit_decision.v1",
        "owner_scope": owner_scope,
        "scenario_id": str(turn.get("scenario_id") or ""),
        "counterpart_key": str(turn.get("counterpart_key") or ""),
        "agent": agent,
        "agent_id": str(turn.get("agent_id") or f"mettle:{agent}"),
        "conversation_id": conversation_id,
        "message_id": message_id,
        "input": _clip(turn.get("input")),
        "output": _clip(turn.get("output")),
        "reasoning": _clip(turn.get("reasoning")),
        "citation_ids": citations,
        "memory_ids": memory_ids,
        "artifact_refs": artifact_refs,
        "operation_summary": op_summary,
        "workflow_run_id": turn.get("workflow_run_id"),
        "workflow_stage": turn.get("workflow_stage"),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "traced_at": str(turn.get("ts") or ""),
        "meko_datapack_id": datapack_id,
    }
    return {
        **core,
        "decision_key": decision_key,
        "evidence_hash": _hash_payload(core),
        "operation_count": len(op_summary),
        "retrieval_count": retrieval_count,
        "memory_write_count": memory_write_count,
        "artifact_write_count": artifact_write_count,
        "artifact_hash": artifact_refs[0] if artifact_refs else None,
    }


def _insert_decision(conn: Any, row: dict[str, Any]) -> bool:
    result = conn.execute(
        f"""
        INSERT INTO {DECISIONS_TABLE} (
            decision_key, evidence_hash, owner_scope, scenario_id, counterpart_key,
            agent, agent_id, conversation_id, message_id, input_summary,
            output_summary, reasoning_summary, citation_ids, memory_ids,
            artifact_hash, artifact_refs, operation_count, retrieval_count,
            memory_write_count, artifact_write_count, input_tokens, output_tokens,
            operation_summary, workflow_run_id, workflow_stage, meko_datapack_id,
            traced_at
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s,
            %s
        )
        ON CONFLICT (decision_key) DO NOTHING
        """,
        (
            row["decision_key"],
            row["evidence_hash"],
            row["owner_scope"],
            row["scenario_id"],
            row["counterpart_key"],
            row["agent"],
            row.get("agent_id") or f"mettle:{row['agent']}",
            row["conversation_id"],
            row.get("message_id") or None,
            row["input"],
            row["output"],
            row.get("reasoning") or None,
            _jsonb(row["citation_ids"]),
            _jsonb(row["memory_ids"]),
            row.get("artifact_hash"),
            _jsonb(row["artifact_refs"]),
            row["operation_count"],
            row["retrieval_count"],
            row["memory_write_count"],
            row["artifact_write_count"],
            row["input_tokens"],
            row["output_tokens"],
            _jsonb(row["operation_summary"]),
            row.get("workflow_run_id"),
            row.get("workflow_stage"),
            row["meko_datapack_id"],
            row.get("traced_at") or None,
        ),
    )
    return bool(getattr(result, "rowcount", 0))


def _derived_events(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events: dict[str, dict[str, Any]] = {}
    for row in rows:
        for artifact_hash in row.get("artifact_refs") or []:
            payload = {
                "schema": "mettle.ysql_audit_event.v1",
                "event_type": "artifact_reference",
                "artifact_hash": artifact_hash,
                "related_decision_key": row["decision_key"],
                "agent": row["agent"],
                "owner_scope": row["owner_scope"],
            }
            key = _hash_payload(
                ["artifact_reference", artifact_hash, row["decision_key"]]
            )
            events[key] = {
                **payload,
                "event_key": key,
                "evidence_hash": _hash_payload(payload),
                "scenario_id": row["scenario_id"],
                "counterpart_key": row["counterpart_key"],
                "artifact_hash": artifact_hash,
                "related_decision_key": row["decision_key"],
                "event_ts": row.get("traced_at"),
            }
        if row.get("workflow_run_id") and row.get("workflow_stage"):
            identity = [
                row["workflow_run_id"],
                row["workflow_stage"],
                row["decision_key"],
            ]
            payload = {
                "schema": "mettle.ysql_audit_event.v1",
                "event_type": "workflow_checkpoint_stage",
                "workflow_run_id": row["workflow_run_id"],
                "workflow_stage": row["workflow_stage"],
                "related_decision_key": row["decision_key"],
                "agent": row["agent"],
                "owner_scope": row["owner_scope"],
            }
            key = _hash_payload(["workflow_checkpoint_stage", *identity])
            events[key] = {
                **payload,
                "event_key": key,
                "evidence_hash": _hash_payload(payload),
                "scenario_id": row["scenario_id"],
                "counterpart_key": row["counterpart_key"],
                "workflow_run_id": row["workflow_run_id"],
                "workflow_stage": row["workflow_stage"],
                "related_decision_key": row["decision_key"],
                "event_ts": row.get("traced_at"),
            }
    return list(events.values())


def _insert_event(conn: Any, event: dict[str, Any]) -> bool:
    result = conn.execute(
        f"""
        INSERT INTO {EVENTS_TABLE} (
            event_key, evidence_hash, owner_scope, scenario_id, counterpart_key,
            event_type, artifact_hash, workflow_run_id, workflow_stage,
            related_decision_key, payload, event_ts
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (event_key) DO NOTHING
        """,
        (
            event["event_key"],
            event["evidence_hash"],
            event["owner_scope"],
            event["scenario_id"],
            event["counterpart_key"],
            event["event_type"],
            event.get("artifact_hash"),
            event.get("workflow_run_id"),
            event.get("workflow_stage"),
            event.get("related_decision_key"),
            _jsonb(
                {
                    key: value
                    for key, value in event.items()
                    if key
                    not in {
                        "event_key",
                        "evidence_hash",
                        "scenario_id",
                        "counterpart_key",
                        "event_ts",
                    }
                }
            ),
            event.get("event_ts") or None,
        ),
    )
    return bool(getattr(result, "rowcount", 0))


def canonical_decision_rows(
    rows: list[dict[str, Any]], limit: int | None = None
) -> list[dict[str, Any]]:
    """Select newest distinct decisions, keeping checkpointed runs as separate instances."""
    selected: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for row in reversed(rows):
        key = (
            str(row.get("agent") or ""),
            str(row.get("input") or ""),
            str(row.get("workflow_run_id") or ""),
        )
        if key in seen:
            continue
        seen.add(key)
        selected.append(row)
        if limit is not None and len(selected) >= limit:
            break
    return list(reversed(selected))


def replay_decision_rows(
    replay: dict[str, Any], *, owner_scope: str
) -> list[dict[str, Any]]:
    datapack_id = str(replay.get("datapack_id") or "")
    scenario_id = str(replay.get("scenario_id") or "")
    counterpart = str(replay.get("counterpart_key") or "")
    rows = []
    for turn in replay.get("turns") or []:
        if not isinstance(turn, dict):
            continue
        enriched = dict(turn)
        enriched.setdefault("scenario_id", scenario_id)
        enriched.setdefault("counterpart_key", counterpart)
        row = decision_row(enriched, datapack_id=datapack_id, owner_scope=owner_scope)
        if row:
            rows.append(row)
    return rows


def sync_replay(replay: dict[str, Any]) -> dict[str, Any]:
    """Index one Meko replay in YSQL and verify exact evidence hashes."""
    if replay.get("status") != "ready":
        return {
            "status": "skipped",
            "reason": f"replay status {replay.get('status') or 'unknown'}",
        }
    owner_scope = normalize_owner_id(str(replay.get("owner_id") or ""))
    if not owner_scope:
        return {"status": "skipped", "reason": "missing owner scope"}
    if owner_scope not in allowed_owner_scopes():
        return {
            "status": "skipped",
            "reason": "owner scope is not approved for central SQL audit export",
            "owner_scope": owner_scope,
        }
    if not configured():
        return {
            "status": "unconfigured",
            "degraded": True,
            "reason": "YSQL audit URL not set",
        }

    datapack_id = str(replay.get("datapack_id") or "")
    scenario_id = str(replay.get("scenario_id") or "")
    counterpart = str(replay.get("counterpart_key") or "")
    raw_rows = replay_decision_rows(replay, owner_scope=owner_scope)
    source_replay_turns = len(raw_rows)
    rows = canonical_decision_rows(raw_rows)

    conn = _connect()
    if conn is None:
        return {
            "status": "unavailable",
            "degraded": True,
            "reason": "YSQL connection failed",
        }
    inserted = 0
    existing = 0
    derived_inserted = 0
    try:
        with conn:
            ensure_schema(conn)
            for row in rows:
                if _insert_decision(conn, row):
                    inserted += 1
                else:
                    existing += 1
            events = _derived_events(rows)
            for event in events:
                if _insert_event(conn, event):
                    derived_inserted += 1

            keys = [row["decision_key"] for row in rows]
            stored = {}
            if keys:
                stored_rows = conn.execute(
                    f"SELECT decision_key, evidence_hash FROM {DECISIONS_TABLE} "
                    "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s",
                    (owner_scope, scenario_id, counterpart),
                ).fetchall()
                stored = {str(key): str(value) for key, value in stored_rows}
            missing = [key for key in keys if key not in stored]
            mismatched = [
                key
                for key in keys
                if key in stored
                and stored[key]
                != next(
                    row["evidence_hash"] for row in rows if row["decision_key"] == key
                )
            ]
            verification = {
                "expected_decisions": len(rows),
                "source_replay_turns": source_replay_turns,
                "inserted_decisions": inserted,
                "existing_decisions": existing,
                "stored_scope_decisions": len(stored),
                "missing_in_ysql": len(missing),
                "mismatched_evidence_hashes": len(mismatched),
                "exact_hash_match": not missing and not mismatched,
                "missing_keys": missing[:8],
                "mismatched_keys": mismatched[:8],
            }
            sync_material = {
                "owner_scope": owner_scope,
                "scenario_id": scenario_id,
                "counterpart_key": counterpart,
                "datapack_id": datapack_id,
                "verification": verification,
                "created_at": _utcnow(),
            }
            sync_id = _hash_payload(sync_material)[:32]
            verification["sync_id"] = sync_id
            run_hash = _hash_payload({**sync_material, "verification": verification})
            conn.execute(
                f"""
                INSERT INTO {SYNC_TABLE} (
                    sync_id, owner_scope, scenario_id, counterpart_key,
                    meko_datapack_id, replay_turn_count, inserted_decision_count,
                    existing_decision_count, derived_event_count, verification, run_hash
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    sync_id,
                    owner_scope,
                    scenario_id,
                    counterpart,
                    datapack_id,
                    source_replay_turns,
                    inserted,
                    existing,
                    derived_inserted,
                    _jsonb(verification),
                    run_hash,
                ),
            )
        return {
            "status": "ready",
            "owner_scope": owner_scope,
            "scenario_id": scenario_id,
            "counterpart_key": counterpart,
            "datapack_id": datapack_id,
            "sync_id": sync_id,
            "run_hash": run_hash,
            "canonical_decisions": len(rows),
            "source_replay_turns": source_replay_turns,
            "inserted_decisions": inserted,
            "existing_decisions": existing,
            "derived_events": len(events),
            "verification": verification,
        }
    except Exception as exc:
        logger.warning("ysql audit sync failed", exc_info=True)
        return {
            "status": "unavailable",
            "degraded": True,
            "reason": type(exc).__name__,
        }
    finally:
        conn.close()


def evidence_summary(
    *, owner_scope: str, scenario_id: str, counterpart_key: str
) -> dict[str, Any]:
    """Return fixed SQL evidence queries and their bounded results."""
    owner_scope = normalize_owner_id(owner_scope) or ""
    if owner_scope not in allowed_owner_scopes():
        return {
            "status": "skipped",
            "reason": "owner scope is not approved for central SQL audit export",
        }
    if not configured():
        return {
            "status": "unconfigured",
            "degraded": True,
            "reason": "YSQL audit URL not set",
        }
    conn = _connect()
    if conn is None:
        return {
            "status": "unavailable",
            "degraded": True,
            "reason": "YSQL connection failed",
        }
    scope = (owner_scope, scenario_id, counterpart_key)
    queries = {
        "decisions_by_agent": (
            f"SELECT agent, COUNT(*)::int AS decisions, "
            f"COALESCE(SUM(input_tokens + output_tokens), 0)::int AS tokens, "
            f"COUNT(*) FILTER (WHERE operation_count > 0)::int AS operation_traced "
            f"FROM {DECISIONS_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "GROUP BY agent ORDER BY agent",
            scope,
        ),
        "decision_hash_index": (
            f"SELECT agent, message_id, evidence_hash, artifact_hash, "
            f"workflow_run_id, workflow_stage, operation_count, "
            f"(input_tokens + output_tokens)::int AS total_tokens, traced_at::text "
            f"FROM {DECISIONS_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "ORDER BY traced_at DESC, agent LIMIT 15",
            scope,
        ),
        "artifact_references": (
            f"SELECT artifact_hash, COUNT(*)::int AS references "
            f"FROM {EVENTS_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "AND artifact_hash IS NOT NULL "
            "GROUP BY artifact_hash ORDER BY artifact_hash LIMIT 12",
            scope,
        ),
        "checkpoint_stages": (
            f"SELECT workflow_run_id, workflow_stage, COUNT(*)::int AS decisions "
            f"FROM {DECISIONS_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "AND workflow_run_id IS NOT NULL "
            "GROUP BY workflow_run_id, workflow_stage "
            "ORDER BY workflow_run_id, workflow_stage LIMIT 12",
            scope,
        ),
        "latest_sync": (
            f"SELECT sync_id, replay_turn_count, inserted_decision_count, "
            f"existing_decision_count, run_hash, created_at::text "
            f"FROM {SYNC_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "ORDER BY created_at DESC LIMIT 1",
            scope,
        ),
    }
    try:
        results = {}
        for name, (sql, params) in queries.items():
            rows = conn.execute(sql, params).fetchall()
            results[name] = {
                "sql": " ".join(sql.split()),
                "rows": [list(row) for row in rows],
            }
        verification_row = conn.execute(
            f"SELECT verification FROM {SYNC_TABLE} "
            "WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s "
            "ORDER BY created_at DESC LIMIT 1",
            scope,
        ).fetchone()
        verification = verification_row[0] if verification_row else None
        return {
            "status": "ready",
            "owner_scope": owner_scope,
            "scenario_id": scenario_id,
            "counterpart_key": counterpart_key,
            "verification": verification,
            "queries": results,
        }
    except Exception as exc:
        logger.warning("ysql audit evidence read failed", exc_info=True)
        return {"status": "unavailable", "degraded": True, "reason": type(exc).__name__}
    finally:
        conn.close()
