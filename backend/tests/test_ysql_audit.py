"""Tests for the owner-gated YugabyteDB/YSQL audit index."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import ysql_audit


class FakeCursor:
    def __init__(self, rows=None, rowcount=0):
        self.rows = rows or []
        self.rowcount = rowcount

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeConnection:
    def __init__(self):
        self.decisions = {}
        self.events = {}
        self.sync_runs = {}
        self.statements = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return None

    def close(self):
        self.closed = True

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split())
        self.statements.append((normalized, params))
        if normalized.startswith(f"INSERT INTO {ysql_audit.DECISIONS_TABLE}"):
            key = params[0]
            existed = key in self.decisions
            if not existed:
                self.decisions[key] = params[1]
            return FakeCursor(rowcount=0 if existed else 1)
        if normalized.startswith(f"INSERT INTO {ysql_audit.EVENTS_TABLE}"):
            key = params[0]
            existed = key in self.events
            if not existed:
                self.events[key] = params[1]
            return FakeCursor(rowcount=0 if existed else 1)
        if normalized.startswith(f"INSERT INTO {ysql_audit.SYNC_TABLE}"):
            self.sync_runs[params[0]] = params
            return FakeCursor(rowcount=1)
        if normalized.startswith(
            f"SELECT decision_key, evidence_hash FROM {ysql_audit.DECISIONS_TABLE}"
        ):
            return FakeCursor(rows=list(self.decisions.items()))
        return FakeCursor()


def turn(agent, message_id, *, stage=None, artifact=None, tokens=(100, 20)):
    return {
        "ts": "2026-12-21T15:00:00+00:00",
        "agent": agent,
        "agent_id": f"mettle:{agent}",
        "conversation_id": f"conv-{agent}",
        "message_id": message_id,
        "input": f"input {message_id}",
        "output": f"output {message_id}",
        "reasoning": "shared memory shaped the answer",
        "citation_ids": ["mem-1", "kb-1"],
        "memory_ids": ["mem-written"],
        "artifact_hash": artifact,
        "workflow_run_id": "run-1" if stage else None,
        "workflow_stage": stage,
        "decision_trace": {
            "operations": [
                {"tool": "context_search", "kind": "retrieval", "status": "success"},
                {
                    "tool": "memory_add",
                    "kind": "memory_write",
                    "status": "success",
                    "memory_ids": ["mem-written"],
                },
                {
                    "tool": "artifact_put",
                    "kind": "artifact_write",
                    "status": "success",
                    "artifact_hash": artifact,
                }
                if artifact
                else {
                    "tool": "llm_generation",
                    "kind": "generation",
                    "status": "success",
                    "input_tokens": tokens[0],
                    "output_tokens": tokens[1],
                },
                {
                    "tool": "llm_generation",
                    "kind": "generation",
                    "status": "success",
                    "input_tokens": tokens[0],
                    "output_tokens": tokens[1],
                },
            ]
        },
    }


def replay():
    return {
        "status": "ready",
        "datapack_id": "dp-contextcon",
        "owner_id": "c_contextcon_demo",
        "scenario_id": "salary_review",
        "counterpart_key": "dana-whitfield--meridianlabs",
        "turns": [
            turn("coach", "msg-1", stage="coach_complete", artifact="a" * 64),
            turn("wingman", "msg-2", stage="wingman_resumed", artifact="b" * 64),
        ],
    }


class YsqlAuditTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {
                "YSQL_AUDIT_DATABASE_URL": "postgresql://yugabyte.example/db",
                "YSQL_AUDIT_OWNER_IDS": "c_contextcon_demo",
            },
            clear=False,
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_owner_gate_prevents_central_export_of_unapproved_users(self):
        data = replay()
        data["owner_id"] = "c_real_user"
        result = ysql_audit.sync_replay(data)
        self.assertEqual(result["status"], "skipped")
        self.assertIn("not approved", result["reason"])

    def test_sync_indexes_decisions_derived_events_and_exact_hash_verification(self):
        conn = FakeConnection()
        with patch.object(ysql_audit, "_connect", return_value=conn):
            result = ysql_audit.sync_replay(replay())
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["inserted_decisions"], 2)
        self.assertEqual(result["existing_decisions"], 0)
        self.assertEqual(len(conn.decisions), 2)
        self.assertGreaterEqual(len(conn.events), 4)
        self.assertEqual(len(conn.sync_runs), 1)
        verification = result["verification"]
        self.assertTrue(verification["exact_hash_match"])
        self.assertEqual(verification["missing_in_ysql"], 0)
        self.assertEqual(verification["mismatched_evidence_hashes"], 0)
        self.assertTrue(conn.closed)

    def test_repeat_sync_is_idempotent_and_does_not_overwrite_decisions(self):
        conn = FakeConnection()
        with patch.object(ysql_audit, "_connect", return_value=conn):
            first = ysql_audit.sync_replay(replay())
            conn.closed = False
            second = ysql_audit.sync_replay(replay())
        self.assertEqual(first["inserted_decisions"], 2)
        self.assertEqual(second["inserted_decisions"], 0)
        self.assertEqual(second["existing_decisions"], 2)
        self.assertEqual(len(conn.decisions), 2)

    def test_sync_indexes_newest_canonical_decision_for_duplicate_inputs(self):
        older = turn("wingman", "msg-old")
        newer = turn("wingman", "msg-new")
        older["input"] = "same live question"
        newer["input"] = "same live question"
        data = replay()
        data["turns"] = [older, newer, turn("coach", "msg-coach")]
        conn = FakeConnection()
        with patch.object(ysql_audit, "_connect", return_value=conn):
            result = ysql_audit.sync_replay(data)
        self.assertEqual(result["canonical_decisions"], 2)
        self.assertEqual(result["source_replay_turns"], 3)
        decision_inserts = [
            params
            for sql, params in conn.statements
            if sql.startswith(f"INSERT INTO {ysql_audit.DECISIONS_TABLE}")
        ]
        message_ids = [params[8] for params in decision_inserts]
        self.assertIn("msg-new", message_ids)
        self.assertNotIn("msg-old", message_ids)

    def test_checkpointed_duplicate_is_a_distinct_decision_instance(self):
        checkpointed = turn("wingman", "msg-checkpoint", stage="wingman_resumed")
        later_plain = turn("wingman", "msg-plain")
        checkpointed["input"] = "same live question"
        later_plain["input"] = "same live question"
        data = replay()
        data["turns"] = [checkpointed, later_plain]
        conn = FakeConnection()
        with patch.object(ysql_audit, "_connect", return_value=conn):
            result = ysql_audit.sync_replay(data)
        self.assertEqual(result["canonical_decisions"], 2)
        decision_inserts = [
            params
            for sql, params in conn.statements
            if sql.startswith(f"INSERT INTO {ysql_audit.DECISIONS_TABLE}")
        ]
        message_ids = [params[8] for params in decision_inserts]
        self.assertIn("msg-checkpoint", message_ids)
        self.assertIn("msg-plain", message_ids)

    def test_validation_reference_is_scoped_to_synthetic_demo_decision(self):
        reference = ysql_audit.validation_evidence_reference(
            owner_scope="c_contextcon_demo",
            scenario_id="salary-review",
            counterpart_key="dana-whitfield--meridianlabs",
        )
        self.assertEqual(reference["canonical_decisions"], 12)
        self.assertTrue(reference["exact_hash_match"])
        self.assertIsNone(
            ysql_audit.validation_evidence_reference(
                owner_scope="c_real_user",
                scenario_id="salary-review",
                counterpart_key="dana-whitfield--meridianlabs",
            )
        )

    def test_decision_row_summarizes_operations_tokens_and_artifacts(self):
        row = ysql_audit.decision_row(
            {
                **turn("coach", "msg-1", artifact="a" * 64),
                "scenario_id": "salary_review",
                "counterpart_key": "dana-whitfield--meridianlabs",
            },
            datapack_id="dp",
            owner_scope="c_contextcon_demo",
        )
        self.assertEqual(row["input_tokens"], 100)
        self.assertEqual(row["output_tokens"], 20)
        self.assertEqual(row["retrieval_count"], 1)
        self.assertEqual(row["memory_write_count"], 1)
        self.assertEqual(row["artifact_write_count"], 1)
        self.assertIn("a" * 64, row["artifact_refs"])
        self.assertEqual(len(row["evidence_hash"]), 64)


if __name__ == "__main__":
    unittest.main()
