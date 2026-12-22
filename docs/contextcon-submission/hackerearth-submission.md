# HackerEarth submission record — Mettle Remembered

Status: **published** on HackerEarth under Challenge 7, **Show Your Work**, on 2026-12-21. The published submission was updated after publication with the hardening evidence below, a regenerated presentation/video, and source archives built from current `main`. This file preserves the source content used for the published submission so later edits can be compared against it.

## Theme

**Show Your Work**

## Project title

**Mettle Remembered**

## Short description

Five conversation agents share one durable Meko context layer — and every recommendation can be replayed to the exact memory, knowledge, artifact, reasoning, and token cost that shaped it.

## Video URL

https://www.youtube.com/watch?v=NJlENYAfmac

## Presentation

Upload: `docs/contextcon-submission/mettle-remembered-presentation.pdf`

## Demo link

https://mettle-xi.vercel.app/contextcon

Product link: https://mettle-xi.vercel.app

## Repository URL

https://github.com/udirobert/mettle

## Documentation links

- Main ContextCon evidence document: https://github.com/udirobert/mettle/blob/main/docs/CONTEXTCON.md
- Demo script: https://github.com/udirobert/mettle/blob/main/docs/contextcon-submission/demo-script.md
- Cross-agent episode evidence: https://github.com/udirobert/mettle/tree/main/docs/contextcon-demo-episode
- YugabyteDB/YSQL audit proof: https://github.com/udirobert/mettle/tree/main/docs/contextcon-demo-episode/ysql
- Benchmark summary: https://github.com/udirobert/mettle/blob/main/docs/contextcon-final-glm5p3-10x10/meko-token-benchmark.md
- Benchmark raw evidence: https://github.com/udirobert/mettle/blob/main/docs/contextcon-final-glm5p3-10x10/meko-token-benchmark.json
- Self-learning verification: https://github.com/udirobert/mettle/blob/main/docs/contextcon-selflearning-verify.json

## Submission body

### What we built

Mettle Remembered is a five-agent counsel system for high-stakes conversations. Scout, Coach, Opponent, Wingman, and Debrief each perform a different role in the lifecycle of one negotiation, but they read and write one owner-scoped Meko datapack rather than starting cold or passing the whole transcript forward.

The judge-facing demo uses a fixed synthetic scenario: Dana Whitfield, the user's manager, has deferred a raise twice. The user is preparing to ask for a $185k base and senior title. Prior context matters: March team-health metrics are still owed, Dana promised a leveling rubric, title can move faster than cash, and above-band cash needs VP sign-off before the compensation cycle closes.

On the live evidence page, a judge can:

1. run one fixed-input Wingman decision;
2. inspect the generated recommendation;
3. replay input → reasoning → output across Coach, Opponent, Wingman, and Debrief;
4. inspect operation-granular traces: retrieval, memory/artifact writes, workflow stage, and provider-reported tokens;
5. compare the same fixed decision with memory on versus memory off;
6. review and explicitly approve a pending synthetic lesson before it is promoted into collective memory;
7. generate or inspect a hash-addressed twelve-decision audit report;
8. inspect the YugabyteDB/YSQL audit index proof: fixed SQL queries, decision hashes, checkpoint rows, artifact references, and exact hash verification.

The demo endpoint is deliberately fixed-input and rate-limited. It does not accept free-form judge input.

### How Meko is used

Mettle uses the context layer as more than a cache:

- **Conversations:** every agent turn is stored with input, output, reasoning, plan, scenario, counterpart, and role metadata.
- **Memory:** quote-verified commitments, counterpart preferences, objections, debrief lessons, and process constraints are shared across agents.
- **Knowledge:** negotiation playbooks and live tactics are indexed once and selectively retrieved rather than pasted into every prompt.
- **Artifacts:** Coach council briefs, Debrief reports, and audit reports are hash-addressed and verified locally on readback.
- **Decision traces:** `/meko/replay` reconstructs the bounded cross-agent input → reasoning → output chain, including retrieval operations, memory/artifact writes, workflow metadata, citations, and token usage.
- **Token accounting:** provider-reported input/output token usage is attached to turns with `track_token_usage` and rendered in each decision trace.
- **Human-reviewed promotion:** debrief lessons remain private until explicit approval; the approval certificate is hash-addressed before the irreversible `memory_promote` call.
- **Checkpoint/resume:** workflow checkpoints are stored as memory pointers plus hash-addressed JSON artifacts, verified in a later process before continuation.
- **Keyed-back SQL audit evidence:** a separate owner-gated YugabyteDB/YSQL schema indexes normalized decision keys, operation summaries, token totals, artifact references, checkpoint stages, and SHA-256 evidence hashes without becoming a second memory write path.
- **Self-learning:** a weak Wingman cash-constraint search was diagnosed, remediated with focused memory and knowledge writes, and reverified through `selflearning_verify`.
- **Datapacks:** the public judge demo uses an isolated synthetic datapack pinned only for the synthetic demo owner; ordinary product users use per-owner datapack isolation.

### Measured evidence

Final live benchmark: **10 baseline runs and 10 Meko runs**, four agents per run, same frozen input set, live Meko Cloud, live Fireworks `glm-5p3`, provider-reported usage, temperature 0.

| Metric                     | Baseline |     Meko |                         Result |
| -------------------------- | -------: | -------: | -----------------------------: |
| mean total tokens / run    |   44,067 |   10,278 |            **4.29× reduction** |
| mean input tokens / run    |   41,279 |    7,512 |            **5.49× reduction** |
| mean cost / run            | $0.07006 | $0.02269 |            **3.09× reduction** |
| mean deterministic quality |    0.931 |    0.950 |     **+0.019, no degradation** |
| mean model latency         |   14.28s |   13.68s |           slightly favors Meko |
| mean wall latency          |   14.36s |   26.93s | sync memory overhead disclosed |

The wall-clock overhead is reported rather than hidden: retrieval is bounded, but synchronous memory writes, artifact writes, audit reconstruction, and token tracking currently add network operations.

### Self-learning evidence

Meko's self-learning surface flagged the live Wingman cash-constraint query as weak coverage: original best score **0.37**. The team added a focused playbook section, a debrief lesson, a tighter live tactic, and a live-tactics knowledge document, then replayed the saved search. Final best score: **0.6758**, outcome **improved**. The final band is still mid rather than high, and that is disclosed in the documentation.

### Post-publication competitive-risk evidence

After publication, the implementation was extended against the strongest prior-winner patterns:

- **Twelve distinct operation-traced decisions:** production replay (32 turns across 4 agent conversations) newest-first deduplication yields 12 distinct decisions across all four agents, and every one includes a granular trace. The audit artifact is `405312a40dfb61624ceeb02ddafc9a513e130eaa057bd3ea6cc5583f6e29b6bf`; its exported content is in the repository.
- **Human-approved collective memory:** a synthetic Dana lesson was promoted only after explicit approval. Review certificate: `9629f29a5bd9295e9859dd903a2e00b1e8ac2919ad27883cc04eab7fe4255e94`; collective memory count incremented to 1.
- **Checkpoint/resume:** Coach checkpoint artifact `1b362272af04fb571598785cfd41e87d06f86822a739ab7829c2fde2f0df08e4` was verified in a second process before Wingman continued; completion artifact `37c6ecdeb5a528b3a720a71908ef74104422e06458496e638088a6df696c6c05`.
- **Memory causality:** the memory-on arm used six memories and two knowledge chunks; the memory-off arm was ephemeral and performed no retrieval/writeback. Comparison artifact: `9c2d4f68cd10ccabb684dd9d571f45f284e0098a3279a4ee0e9170a1ecc67440`. Repeated judge comparisons are now ephemeral for decision writeback as well, so exercising the control cannot displace the canonical replay evidence.
- **External YugabyteDB/YSQL audit index:** a real YugabyteDB `PostgreSQL 15.12-YB-2026.1.3.2-b0` validation engine indexed **12 canonical decisions** from **32 replayed turns**. All 12 are operation-traced; verification reported **0 missing rows**, **0 evidence-hash mismatches**, and `exact_hash_match: true`. Fixed SQL outputs cover per-agent decisions/tokens, decision hashes, artifact references, checkpoint stages, and sync identity. The proof bundle and schema are in `docs/contextcon-demo-episode/ysql/`; the exported canonical row payloads allowed independent recomputation of all 12 evidence hashes (`verify_hashes.py`, zero mismatches); the JSON/proof were also written back into Meko as artifacts `c5d460d9ecec96cb0182cde5808188f342af563adda91409f643793d17378b51` and `5cddf8f2e99f1b6a5214a08e33b8186e81f32bdcdc99cecf85fbb3b7b3012da6`.
- **Replay/index alignment:** the live judge replay distinguishes the immutable 32-turn canonical episode from later judge-control history, keeps repeated comparisons ephemeral for writeback, and prefers exact canonical SQL trace timestamps when duplicate decision rows exist. The audit card separately reports distinct decisions and raw traced-turn totals.
- **AMP/YSQL inside the datapack:** still verified as a blocker rather than claimed. AMP discovery returned not-found and the datapack exposed no YSQL connection fields; probe artifact `13fa92cc964497709683ca352f9a898883bafde3063f43171546368b6f348671` documents the negative evidence. The SQL audit index is therefore explicitly external and keyed back to Meko evidence, not a misrepresented Meko-native SQL capability.

### Privacy and evidence posture

- Dana Whitfield and Meridian Labs are synthetic.
- No real salary threads or sensitive user data are used in the public demo.
- Debrief commitment writes are fail-closed: no verbatim transcript quote, no durable commitment memory.
- Exact owner/counterpart metadata controls what is promoted into prompts.
- The product remains fail-open when Meko is unavailable.
- The YSQL export is owner-gated to the synthetic demo owner. Ordinary Mettle user content is not copied into a central SQL audit database, and the published evidence bundle contains no database credentials.
- No real-user adoption or impact is claimed. The public evidence is synthetic, and the lightweight deployment telemetry is process-local/server-log oriented rather than durable user-impact evidence. A legitimate impact claim would require a genuine, consented, non-sensitive product use that the participant agrees may be summarized; no such artifact exists yet.

### Pre-existing-work disclosure

Mettle existed before ContextCon as a conversation-agent product. The ContextCon-specific work is the shared Meko context layer and evidence surface: retrieval, agent-attributed conversation traces, memory writeback, artifact verification, cross-agent replay, audit generation, YugabyteDB/YSQL audit indexing, token instrumentation, the benchmark harness, self-learning remediation, deployment isolation, and documentation. The submission does not represent the pre-existing product alone as new hackathon work.

## Judge quick path

1. Open https://mettle-xi.vercel.app/contextcon.
2. Click **Run Wingman decision** and wait for the recommendation.
3. Let replay refresh automatically, or click **Replay traced decisions**.
4. Inspect one Wingman turn: input, recorded reasoning, output, citations, retrieval/write operations, and token use.
5. Click **Compare memory on/off** and inspect the causal difference.
6. Click **Review memory promotion**, read a pending synthetic lesson, and optionally approve it.
7. Click **Generate audit artifact** or inspect the linked exported audit report.
8. Inspect the **YugabyteDB / YSQL audit evidence** panel and open the machine-readable export.
9. Click **Verify artifact hash** on the Coach or Debrief turn, then check the benchmark table and raw artifacts.
