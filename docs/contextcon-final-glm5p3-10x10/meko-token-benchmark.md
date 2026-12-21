# ContextCon token benchmark — Mettle

Comparison: replaying the full longitudinal context to every agent versus selective Meko retrieval through `context_search` / collective memory / knowledge chunks.

- Generated: `2026-12-21T16:33:01Z`
- Runs per mode: `10`
- Agents per run: `coach, opponent, wingman, debrief`
- Scenario/input set: `benchmark_salary_review/frozen-transcript-v2` (frozen across modes and repetitions)
- Corpus replay size: `7444` estimated input tokens before prompt scaffolding
- LLM mode: `live`
- Meko mode: `live`
- Datapack: `4d45f6a2-7780-4b11-86d2-ecca57b23acf`

| Mode     | Mean total tokens | Mean input | Mean output | Mean cost | Mean model latency | Mean wall latency | Mean quality |
| -------- | ----------------: | ---------: | ----------: | --------: | -----------------: | ----------------: | -----------: |
| baseline |             44067 |      41279 |        2789 |  $0.07006 |           14279 ms |          14361 ms |         0.93 |
| meko     |             10278 |       7512 |        2766 |  $0.02269 |           13682 ms |          26934 ms |         0.95 |

## Headline

- Token reduction factor: **4.29x**
- Input-token reduction factor: **5.49x**
- Quality delta (Meko minus baseline): **+0.02** on a 0–1 deterministic rubric
- Cost reduction factor: **3.09x**
- Model-latency ratio (baseline / Meko): **1.04x**

## Meko operation overhead

- Mean MCP HTTP operations per Meko run: **27.6**
- Mean time inside those operations: **13.17s**
- Mean transport/operation errors per run: **0.0**

## Tokens per agent

| Agent    | Baseline mean tokens | Meko mean tokens |
| -------- | -------------------: | ---------------: |
| coach    |                27241 |             7025 |
| debrief  |                  884 |              896 |
| opponent |                 7861 |             1177 |
| wingman  |                 8082 |             1180 |

## Methodology

- The baseline receives the entire frozen longitudinal corpus in each agent prompt — the conventional full-context handoff.
- The Meko run receives only bounded `context_search` results: relevant memories, knowledge chunks, and prior conversation hits.
- The seeded memory fixture is frozen across repeated measurement runs. This is deliberate: repeating one identical input while writing each output back would test near-duplicate memory accumulation, not the token cost of equivalent context access. The write-back path is exercised in seeding and the product demo; turns, artifacts, token tracking, and audit writes remain live here.
- Coach runs three adversarial perspectives plus one synthesis; Opponent, Wingman, and Debrief each run one task. Tokens are summed across all model invocations in the run.
- Provider usage metadata is used when available. Otherwise `o200k_base` tokenization is a consistent estimator and is labeled as such in the JSON call records.
- Quality is a transparent deterministic rubric over facts deliberately removed from the base scenario and present only in prior context. It accepts evidence-shaped paraphrases (for example, title-now plus dated-cash sequencing) rather than requiring exact source strings, and Debrief is scored on verified structured commitments. It is a regression check for context loss, not a claim of absolute model quality.
- Wall latency includes Meko retrieval/write overhead in the Meko mode. Model latency isolates generation calls; both are reported because sync memory writes are architectural overhead.
