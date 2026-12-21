"""Tests for the ContextCon full-replay versus selective-recall benchmark."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_core.messages import HumanMessage, SystemMessage

from scripts.benchmark_meko_tokens import (
    CallRecord,
    EpisodeResult,
    MeteredLLM,
    UsageRecorder,
    aggregate,
    build_corpus,
    count_text_tokens,
    full_replay_snapshot,
    local_selective_snapshot,
    present_memory_facts,
    run_episode,
)


class BenchmarkCorpusTests(unittest.TestCase):
    def test_corpus_contains_memory_only_facts_and_noise(self):
        corpus = build_corpus(1)

        self.assertGreater(corpus.token_estimate, 4000)
        self.assertGreaterEqual(len(corpus.memory_facts), 6)
        self.assertGreaterEqual(len(corpus.noise_facts), 12)
        self.assertIn("March team-health metrics", corpus.full_text)
        self.assertIn("leveling rubric by Friday", corpus.full_text)
        self.assertIn("Unrelated memory noise", corpus.full_text)

    def test_full_replay_is_much_larger_than_selective_snapshot(self):
        corpus = build_corpus(1)
        full = full_replay_snapshot("prepare", corpus)
        selective = local_selective_snapshot("prepare", corpus)

        full_tokens = count_text_tokens(full["memories"][0]["text"])
        selective_tokens = count_text_tokens(
            "\n".join(
                item["text"] for item in selective["memories"] + selective["knowledge"]
            )
        )
        self.assertGreater(full_tokens / selective_tokens, 4)

    def test_memory_fact_detection_requires_all_terms(self):
        text = (
            "The March team-health metrics are missing; Dana's rubric arrives Friday."
        )
        self.assertIn("march_metrics", present_memory_facts(text))
        self.assertIn("rubric_friday", present_memory_facts(text))
        self.assertNotIn("title_cash", present_memory_facts(text))

    def test_memory_fact_detection_accepts_evidence_shaped_paraphrases(self):
        text = (
            "Ask for the senior title now plus a dated cash review before the cycle closes. "
            "Also repair the team-health metrics gap that never landed."
        )
        self.assertIn("march_metrics", present_memory_facts(text))
        self.assertIn("title_cash", present_memory_facts(text))


class MeteredLLMTests(unittest.TestCase):
    def test_batch_records_each_prompt_and_provider_style_usage(self):
        recorder = UsageRecorder("baseline", 1, "run")
        llm = MeteredLLM(agent="coach", recorder=recorder)
        messages = [
            [
                SystemMessage(content="You are a hostile analyst."),
                HumanMessage(content="context one"),
            ],
            [
                SystemMessage(
                    content="You are a negotiation coach trained in Chris Voss's methods."
                ),
                HumanMessage(content="context two"),
            ],
        ]

        responses = llm.batch(messages)

        self.assertEqual(len(responses), 2)
        self.assertEqual(len(recorder.calls), 2)
        self.assertEqual(recorder.calls[0].operation, "coach_perspective_skeptic")
        self.assertGreater(recorder.calls[0].input_tokens, 0)
        self.assertGreater(recorder.calls[0].output_tokens, 0)

    def test_offline_episode_meko_uses_fewer_tokens_at_equal_quality(self):
        corpus = build_corpus(1)
        baseline = run_episode(
            mode="baseline",
            run_index=1,
            corpus=corpus,
            owner="c_test",
            use_live_llm=False,
            live_meko=False,
            input_cost_per_million=0.1,
            output_cost_per_million=0.6,
        )
        selective = run_episode(
            mode="meko",
            run_index=1,
            corpus=corpus,
            owner="c_test",
            use_live_llm=False,
            live_meko=False,
            input_cost_per_million=0.1,
            output_cost_per_million=0.6,
        )

        self.assertEqual(len(baseline.calls), 7)
        self.assertEqual(len(selective.calls), 7)
        self.assertGreater(baseline.total_tokens / selective.total_tokens, 5)
        self.assertEqual(baseline.overall_quality, 1.0)
        self.assertEqual(selective.overall_quality, 1.0)
        self.assertFalse(
            [call for call in baseline.calls + selective.calls if call.error]
        )

    def test_aggregate_sums_multiple_coach_calls_within_each_run(self):
        def call(agent: str, tokens: int) -> CallRecord:
            return CallRecord(
                run_id="r",
                mode="baseline",
                run_index=1,
                agent=agent,
                operation="op",
                input_tokens=tokens,
                output_tokens=0,
                total_tokens=tokens,
                estimated_input_tokens=tokens,
                estimated_output_tokens=0,
                usage_source="test",
                latency_ms=1.0,
            )

        row = EpisodeResult(mode="baseline", run_index=1, run_id="r")
        row.calls = [call("coach", 100), call("coach", 200), call("wingman", 50)]
        row.total_tokens = 350
        row.input_tokens = 350
        row.quality = {"coach": 1.0}
        row.overall_quality = 1.0

        summary = aggregate([row])

        self.assertEqual(summary["baseline"]["tokens_by_agent"]["coach"], 300)
        self.assertEqual(summary["baseline"]["tokens_by_agent"]["wingman"], 50)


if __name__ == "__main__":
    unittest.main()
