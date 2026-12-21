"""Tests for the opt-in Meko shared-context layer."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko


class FakeMekoClient:
    def __init__(self, context_result=None):
        self.calls = []
        self.context_result = context_result or {"results": {}}

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return None

    def close(self):
        return None

    def call(self, tool, arguments):
        self.calls.append((tool, arguments))
        if tool == "datapack_search":
            return {"datapacks": [{"id": "dp-owner"}]}
        if tool == "conversation_create":
            return {"id": "conv-owner"}
        if tool == "context_search":
            return self.context_result
        if tool == "memory_search":
            return getattr(self, "memory_search_result", {"results": []})
        if tool == "memory_add":
            return {"results": [{"id": "mem-1"}]}
        if tool == "conversation_add_message":
            return {"message_id": "msg-1"}
        if tool == "artifact_put":
            return {"content_hash": arguments.get("content_hash", "sha")}
        return {}


def state(owner="c_alice"):
    return {
        "client_id": owner,
        "scenario_id": "salary_review",
        "stakes": "Senior IC salary review",
        "counterpart_profile": {
            "name": "Dana Whitfield",
            "organization": "Meridian Labs",
            "concerns": ["Scope expanded without leveling"],
        },
    }


class ReplayFakeMekoClient(FakeMekoClient):
    def call(self, tool, arguments):
        self.calls.append((tool, arguments))
        if tool == "datapack_search":
            return {"datapacks": [{"id": "dp-owner"}]}
        if tool == "conversation_list":
            return {
                "conversations": [
                    {"id": "conv-match", "agent_id": "mettle:coach"},
                    {"id": "conv-other", "agent_id": "mettle:debrief"},
                ]
            }
        if tool == "conversation_get":
            if arguments["conversation_id"] == "conv-other":
                return {
                    "metadata": {
                        "product": "mettle",
                        "owner_id": "c_alice",
                        "counterpart_key": "someone-else",
                    },
                    "messages": [],
                }
            return {
                "metadata": {
                    "product": "mettle",
                    "owner_id": "c_alice",
                    "counterpart_key": "dana-whitfield--meridianlabs",
                },
                "messages": [
                    {
                        "message_id": "msg-1",
                        "input": "Prepare the review.",
                        "output": "Open with scope before number.",
                        "reasoning": "A prior leveling-rubric commitment shaped the opening.",
                        "plan": ["Recall memory.", "Prepare advice."],
                        "metadata": {
                            "scenario_id": "salary_review",
                            "citation_ids": ["mem-1"],
                            "artifact_hash": "abc123",
                            "decision_trace": {
                                "schema": "mettle.decision_trace.v1",
                                "operations": [
                                    {"tool": "context_search", "kind": "retrieval"}
                                ],
                            },
                        },
                        "created_at": "2026-12-21 13:00:00+00:00",
                    }
                ],
            }
        return {}


class MemoryPrivacyFakeMekoClient(FakeMekoClient):
    def call(self, tool, arguments):
        self.calls.append((tool, arguments))
        if tool == "datapack_search":
            return {"datapacks": [{"id": "dp-owner"}]}
        if tool == "conversation_list":
            return {
                "conversations": [
                    {"id": "conv-match", "agent_id": "mettle:coach"},
                    {"id": "conv-other", "agent_id": "mettle:debrief"},
                ]
            }
        if tool == "conversation_get":
            if arguments["conversation_id"] == "conv-match":
                return {
                    "metadata": {
                        "product": "mettle",
                        "owner_id": "c_alice",
                        "counterpart_key": "dana-whitfield--meridianlabs",
                    }
                }
            return {
                "metadata": {
                    "product": "mettle",
                    "owner_id": "c_alice",
                    "counterpart_key": "someone-else",
                }
            }
        if tool == "memory_get_all":
            return {
                "total_pages": 1,
                "memories": [
                    {
                        "id": "auto-1",
                        "conversation_id": "conv-match",
                        "agent_id": "mettle:coach",
                    },
                    {
                        "id": "explicit-1",
                        "conversation_id": "convmatch",
                        "agent_id": "mettle:debrief",
                    },
                    {
                        "id": "other-1",
                        "conversation_id": "conv-other",
                        "agent_id": "mettle:coach",
                    },
                ],
            }
        if tool == "memory_get_by_id":
            rows = {
                "auto-1": {
                    "id": "auto-1",
                    "memory": "Dana deferred the prior compensation review.",
                    "metadata": {"meko_datapack_id": "dp-owner"},
                },
                "explicit-1": {
                    "id": "explicit-1",
                    "memory": "Dana committed to send the leveling rubric.",
                    "metadata": {
                        "kind": "commitment",
                        "verified": True,
                        "counterpart_key": "dana-whitfield--meridianlabs",
                    },
                },
                "other-1": {
                    "id": "other-1",
                    "memory": "A different counterpart prefers email.",
                    "metadata": {"counterpart_key": "someone-else"},
                },
            }
            return rows[arguments["memory_id"]]
        if tool in {"memory_delete_by_id", "conversation_delete"}:
            return {"deleted": True}
        return {}


class MekoConfigTests(unittest.TestCase):
    def test_datapack_defaults_to_per_owner_isolation(self):
        with patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}):
            alice = meko._datapack_name("c_alice")
            bob = meko._datapack_name("c_bob")
        self.assertNotEqual(alice, bob)
        self.assertTrue(alice.startswith("mettle-contextcon-"))

    def test_shared_demo_datapack_is_explicit_opt_in(self):
        cfg = {"MEKO_API_KEY": "k", "METTLE_MEKO_SHARED_DEMO": "1"}
        with patch.object(meko, "_config", return_value=cfg):
            self.assertEqual(meko._datapack_name("c_alice"), "mettle-contextcon")
            self.assertEqual(meko._datapack_name("c_bob"), "mettle-contextcon")

    def test_config_reads_shared_demo_environment_flag(self):
        with patch.dict(
            os.environ,
            {"MEKO_API_KEY": "k", "METTLE_MEKO_SHARED_DEMO": "1"},
            clear=True,
        ):
            self.assertEqual(meko._config().get("METTLE_MEKO_SHARED_DEMO"), "1")

    def test_contextcon_demo_datapack_override_does_not_share_other_owners(self):
        cfg = {
            "MEKO_API_KEY": "k",
            "METTLE_CONTEXTCON_DATAPACK_ID": "dp-contextcon-clean",
        }
        fake = FakeMekoClient()
        with patch.object(meko, "_config", return_value=cfg):
            self.assertEqual(
                meko._datapack(fake, "c_contextcon_demo"), "dp-contextcon-clean"
            )
            self.assertEqual(meko._datapack(fake, "c_alice"), "dp-owner")

    def test_config_reads_contextcon_demo_datapack_environment_flag(self):
        with patch.dict(
            os.environ,
            {"METTLE_CONTEXTCON_DATAPACK_ID": "dp-contextcon-clean"},
            clear=True,
        ):
            self.assertEqual(
                meko._config().get("METTLE_CONTEXTCON_DATAPACK_ID"),
                "dp-contextcon-clean",
            )

    def test_disabled_without_key_is_fail_open(self):
        with patch.object(meko, "_config", return_value={}):
            snapshot = meko.recall("anything", state(), role="coach")
        self.assertEqual(snapshot["status"], "disabled")
        self.assertEqual(snapshot["memories"], [])


class MekoOperationTests(unittest.TestCase):
    def setUp(self):
        meko._datapack_cache.clear()
        meko._conversation_cache.clear()

    def tearDown(self):
        meko._datapack_cache.clear()
        meko._conversation_cache.clear()

    def test_remember_fact_uses_owner_datapack_and_machine_metadata(self):
        fake = FakeMekoClient()
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            written = meko.remember_fact(
                "debrief",
                state(),
                "Dana committed to send the leveling rubric.",
                kind="commitment",
            )

        self.assertEqual(written["id"], "mem-1")
        search_args = next(
            args for tool, args in fake.calls if tool == "datapack_search"
        )
        self.assertNotEqual(search_args["name"], "mettle-contextcon")
        add_args = next(args for tool, args in fake.calls if tool == "memory_add")
        self.assertEqual(add_args["datapack_id"], "dp-owner")
        metadata = json.loads(add_args["metadata"])
        self.assertEqual(metadata["owner_id"], "c_alice")
        self.assertEqual(metadata["counterpart_key"], "dana-whitfield--meridianlabs")
        self.assertEqual(metadata["kind"], "commitment")

    def test_remember_facts_dedupe_skips_exact_owner_scoped_rows(self):
        text = "Dana committed to send the leveling rubric."
        fake = FakeMekoClient()
        fake.memory_search_result = {
            "results": [
                {
                    "id": "existing-1",
                    "memory": text,
                    "metadata": {
                        "product": "mettle",
                        "owner_id": "c_alice",
                        "counterpart_key": "dana-whitfield--meridianlabs",
                    },
                },
                {
                    "id": "other-owner",
                    "memory": text,
                    "metadata": {
                        "product": "mettle",
                        "owner_id": "c_bob",
                        "counterpart_key": "dana-whitfield--meridianlabs",
                    },
                },
            ]
        }
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            rows = meko.remember_facts(
                "debrief",
                state(),
                [{"text": text, "kind": "commitment"}],
                dedupe=True,
            )

        self.assertEqual(rows[0]["id"], "existing-1")
        self.assertTrue(rows[0]["existing"])
        self.assertFalse(any(tool == "memory_add" for tool, _ in fake.calls))

    def test_recall_normalizes_memory_knowledge_and_conversation_hits(self):
        context_result = {
            "results": {
                "memory": [
                    {"id": "m1", "memory": "Dana cares about leveling.", "score": 0.8}
                ],
                "knowledge_base": [
                    {"id": "k1", "chunk_text": "Anchor with scope before number."}
                ],
                "conversation": {
                    "hits": [
                        {
                            "id": "h1",
                            "input": "What if she doubts scope?",
                            "output": "Ask for the rubric.",
                        }
                    ]
                },
            },
            "token_savings": {"tokens_saved": 1200},
        }
        fake = FakeMekoClient(context_result)
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            snapshot = meko.recall("What does Dana care about?", state(), role="coach")

        self.assertEqual(snapshot["status"], "ready")
        self.assertEqual(snapshot["memories"][0]["id"], "m1")
        self.assertEqual(snapshot["knowledge"][0]["kind"], "knowledge_base")
        self.assertIn(
            "What if she doubts scope?", snapshot["conversation_hits"][0]["text"]
        )
        prompt = meko.format_snapshot_for_prompt(snapshot)
        self.assertIn("Dana cares about leveling", prompt)
        self.assertIn("1200 tokens", prompt)

    def test_recall_uses_wide_context_window_before_memory_search_fallback(self):
        exact_row = {
            "id": "exact-lesson",
            "memory": "Debrief lesson with Dana Whitfield: the March team-health metrics are still owed.",
            "score": 0.4,
            "metadata": {
                "product": "mettle",
                "kind": "debrief_lesson",
                "owner_id": "c_alice",
                "counterpart_key": "dana-whitfield--meridianlabs",
            },
        }
        context_result = {
            "results": {
                "memory": [
                    {"id": "generic", "memory": "A generic near match.", "score": 0.9},
                    *[
                        {"id": f"filler-{index}", "memory": "noise"}
                        for index in range(20)
                    ],
                    exact_row,
                ],
            }
        }
        fake = FakeMekoClient(context_result)
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            snapshot = meko.recall("Prepare for Dana.", state(), role="coach")

        self.assertEqual(snapshot["memories"][0]["id"], "exact-lesson")
        self.assertFalse(
            [tool for tool, _args in fake.calls if tool == "memory_search"]
        )
        search_args = next(
            args for tool, args in fake.calls if tool == "context_search"
        )
        self.assertGreaterEqual(search_args["limit"], 50)

    def test_high_level_operations_share_one_mcp_transport(self):
        created = []

        def make_client():
            client = FakeMekoClient()
            created.append(client)
            return client

        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", side_effect=make_client),
        ):
            meko.remember_fact(
                "debrief",
                state(),
                "Dana committed to send the rubric.",
                kind="commitment",
            )
            meko.record_turn(
                "coach",
                state(),
                input_text="Prepare.",
                output_text="Open with scope.",
                reasoning="Memory changed the opening.",
            )

        self.assertEqual(len(created), 1)

    def test_recall_promotes_exact_counterpart_memory_without_cross_counterpart_noise(
        self,
    ):
        context_result = {
            "results": {
                "memory": [
                    {"id": "generic", "memory": "A generic near match.", "score": 0.9}
                ],
            }
        }

        class MemorySearchFakeClient(FakeMekoClient):
            def call(self, tool, arguments):
                if tool == "memory_search":
                    return {
                        "results": [
                            {
                                "id": "exact-lesson",
                                "memory": "Debrief lesson with Dana Whitfield: the March team-health metrics are still owed.",
                                "score": 0.4,
                                "metadata": {
                                    "product": "mettle",
                                    "kind": "debrief_lesson",
                                    "owner_id": "c_alice",
                                    "counterpart_key": "dana-whitfield--meridianlabs",
                                },
                            },
                            {
                                "id": "other-person",
                                "memory": "Priya cares about consistency.",
                                "score": 0.95,
                                "metadata": {
                                    "product": "mettle",
                                    "kind": "counterpart_preference",
                                    "owner_id": "c_alice",
                                    "counterpart_key": "priya-raman--castell",
                                },
                            },
                        ]
                    }
                return super().call(tool, arguments)

        fake = MemorySearchFakeClient(context_result)
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            snapshot = meko.recall("Prepare for Dana.", state(), role="coach")

        ids = [item["id"] for item in snapshot["memories"]]
        self.assertEqual(ids[0], "exact-lesson")
        self.assertIn("generic", ids)
        self.assertNotIn("other-person", ids)

    def test_record_turn_carries_reasoning_plan_and_seed(self):
        fake = FakeMekoClient()
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            written = meko.record_turn(
                "coach",
                state(),
                input_text="Prepare the salary review.",
                output_text="Open with scope before number.",
                reasoning="The recalled commitment changes the opening.",
                plan=["Recall memory.", "Prepare advice."],
            )

        self.assertEqual(written["conversation_id"], "conv-owner")
        args = next(
            args for tool, args in fake.calls if tool == "conversation_add_message"
        )
        self.assertEqual(
            args["reasoning"], "The recalled commitment changes the opening."
        )
        self.assertEqual(args["plan"], ["Recall memory.", "Prepare advice."])
        self.assertTrue(args["seed"])

    def test_recall_exposes_bounded_logical_retrieval_operations(self):
        context_result = {
            "results": {
                "memory": [
                    {"id": "generic", "memory": "A generic near match.", "score": 0.9}
                ],
            },
            "token_savings": {"tokens_saved": 42},
        }

        class MemorySearchFakeClient(FakeMekoClient):
            def call(self, tool, arguments):
                if tool == "memory_search":
                    return {
                        "results": [
                            {
                                "id": "exact-lesson",
                                "memory": "Debrief lesson with Dana Whitfield: metrics are still owed.",
                                "metadata": {
                                    "product": "mettle",
                                    "owner_id": "c_alice",
                                    "counterpart_key": "dana-whitfield--meridianlabs",
                                },
                            }
                        ]
                    }
                return super().call(tool, arguments)

        fake = MemorySearchFakeClient(context_result)
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            snapshot = meko.recall("Prepare for Dana.", state(), role="coach")

        operations = snapshot["operations"]
        self.assertEqual(operations[0]["tool"], "context_search")
        self.assertEqual(operations[0]["kind"], "retrieval")
        self.assertTrue(any(op["tool"] == "memory_search" for op in operations))

    def test_decision_trace_combines_retrieval_writes_and_token_use(self):
        snapshot = {
            "status": "ready",
            "query": "Prepare for Dana.",
            "memories": [{"id": "m1", "text": "Dana needs metrics."}],
            "knowledge": [],
            "conversation_hits": [],
            "token_savings": {"tokens_saved": 42},
            "operations": [
                {
                    "tool": "context_search",
                    "kind": "retrieval",
                    "status": "success",
                    "result_count": 1,
                }
            ],
        }
        trace = meko.decision_trace(
            snapshot,
            usage={"input_tokens": 100, "output_tokens": 20},
            artifact={
                "content_hash": "a" * 64,
                "confirmed": True,
                "filename": "brief.json",
            },
            memory_ids=["m1"],
        )
        kinds = [op["kind"] for op in trace["operations"]]
        self.assertEqual(
            kinds, ["retrieval", "memory_write", "artifact_write", "generation"]
        )
        self.assertEqual(trace["retrieval"]["counts"]["memory"], 1)
        self.assertEqual(trace["retrieval"]["citations"][0]["id"], "m1")

    def test_memory_ablation_disables_recall_without_touching_meko(self):
        ablated = {**state(), "meko_memory_enabled": False}
        with patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}):
            snapshot = meko.recall("Prepare for Dana.", ablated, role="wingman")
        self.assertEqual(snapshot["status"], "disabled")
        self.assertEqual(snapshot["reason"], "memory ablated for comparison")

    def test_ephemeral_ablation_does_not_write_turns_or_token_usage(self):
        ephemeral = {**state(), "meko_ephemeral": True}
        fake = FakeMekoClient()
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            turn = meko.record_turn(
                "wingman",
                ephemeral,
                input_text="Question",
                output_text="Answer",
                reasoning="Comparison arm.",
            )
            tracked = meko.track_token_usage(
                "wingman",
                ephemeral,
                name="ablation",
                input_tokens=1,
                output_tokens=1,
            )
        self.assertIsNone(turn)
        self.assertFalse(tracked)
        self.assertFalse(fake.calls)

    def test_promotion_requires_explicit_human_approval_before_any_network_call(self):
        with patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}):
            result = meko.promote_reviewed_memory(
                state(),
                "2f8184bf-df8d-4936-98ea-28e6bebd9edf",
                approved=False,
                reviewer="tester",
            )
        self.assertFalse(result["promoted"])
        self.assertIn("explicit approval", result["reason"])

    def test_trace_replay_filters_exact_owner_counterpart_metadata(self):
        fake = ReplayFakeMekoClient()
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            replay = meko.trace_replay(state(), limit=10)

        self.assertEqual(replay["status"], "ready")
        self.assertEqual(replay["turn_count"], 1)
        self.assertEqual(replay["agents"], ["mettle:coach"])
        turn = replay["turns"][0]
        self.assertEqual(turn["input"], "Prepare the review.")
        self.assertEqual(turn["citation_ids"], ["mem-1"])
        self.assertEqual(turn["artifact_hash"], "abc123")
        self.assertIn("prior leveling-rubric commitment", turn["reasoning"])
        self.assertEqual(
            turn["decision_trace"]["operations"][0]["tool"], "context_search"
        )

    def test_memory_read_and_forget_include_auto_extracted_rows_by_exact_conversation(
        self,
    ):
        fake = MemoryPrivacyFakeMekoClient()
        ref = "dana-whitfield--meridianlabs"
        with (
            patch.object(meko, "_config", return_value={"MEKO_API_KEY": "k"}),
            patch.object(meko, "MekoClient", return_value=fake),
        ):
            rows = meko.memories_for_counterpart(state(), ref)
            deleted = meko.forget_counterpart(state(), ref)

        self.assertEqual([row["id"] for row in rows], ["auto-1", "explicit-1"])
        self.assertEqual(rows[0]["kind"], "extracted_learning")
        self.assertEqual(rows[1]["kind"], "commitment")
        self.assertEqual(deleted, 2)
        deleted_memory_ids = [
            args["memory_id"]
            for tool, args in fake.calls
            if tool == "memory_delete_by_id"
        ]
        self.assertEqual(deleted_memory_ids, ["auto-1", "explicit-1"])
        deleted_conversations = [
            args["conversation_id"]
            for tool, args in fake.calls
            if tool == "conversation_delete"
        ]
        self.assertEqual(deleted_conversations, ["conv-match"])


if __name__ == "__main__":
    unittest.main()
