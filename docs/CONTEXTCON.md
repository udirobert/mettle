# Mettle Remembered — ContextCon submission documentation

**Theme:** Show Your Work, with the token-efficiency measurement included as supporting evidence.

**One sentence:** Mettle is a five-agent counsel system for high-stakes conversations whose agents share one durable Meko context layer — and whose recommendations can be replayed back to the exact memory, knowledge, artifact, and reasoning that shaped them.

## Why this problem matters

A salary review, investor renewal, or difficult partner conversation is not a one-shot chat. Preparation, rehearsal, live support, and debrief happen at different times and through different agent roles. If each role starts cold, the user has to reconstruct the same history repeatedly; if the system passes the whole history forward, cost and latency grow and important facts are buried.

Mettle's demo wedge is deliberately concrete and synthetic: Dana Whitfield, the user's manager, has deferred a raise twice. The user is preparing to ask for a $185k base and senior title. Prior context matters: March team-health metrics are still owed, Dana promised a leveling rubric, title can move faster than cash, and above-band cash needs VP sign-off before the cycle closes.

## What the five agents share

| Agent    | Reads from shared context                                             | Writes back                                                                          |
| -------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Scout    | counterpart memory and approved evidence rules                        | normalized reviewable claim leads and the triage decision trace                      |
| Coach    | commitments, counterpart preferences, playbook knowledge, prior turns | council brief artifact, decision trace, token usage                                  |
| Opponent | objections and evidence gaps the Coach found                          | rehearsal turn, decision trace, token usage                                          |
| Wingman  | live tactic knowledge plus commitments and process constraints        | live-assist turn, decision trace, token usage                                        |
| Debrief  | transcript and prior context                                          | quote-verified commitments, lessons, report artifact, audit artifact, decision trace |

The product remains fail-open: without `MEKO_API_KEY`, the deterministic local path still works. With Meko enabled, each agent writes with its own agent id (`mettle:coach`, `mettle:opponent`, and so on) into the same owner-scoped datapack, while recall searches across those agents.

## Meko feature map

| Meko surface                   | Where Mettle uses it                                                                                                                                                       |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `context_search`               | bounded cross-agent recall before Coach, Opponent, and Wingman generation in `backend/context/meko.py`                                                                     |
| `memory_add` / memory metadata | quote-verified commitments, debrief lessons, counterpart preferences, and constraints written by Debrief/seeding                                                           |
| conversations                  | every agent turn is stored with input, output, reasoning, plan, scenario, counterpart, and role metadata                                                                   |
| decision traces                | `/meko/replay` reconstructs input → reasoning → output across agents, including per-decision retrieval, write, workflow, and token-operation metadata                      |
| knowledge base                 | `backend/knowledge/negotiation-playbook.md` and `backend/knowledge/live-tactics.md` are indexed once and selectively retrieved                                             |
| artifacts                      | Coach council briefs, Debrief reports, and audit reports are hash-addressed; readback verifies SHA-256 locally                                                             |
| `track_token_usage`            | provider-measured input/output tokens are attached to each agent turn and rendered in the operation timeline                                                               |
| `memory_promote` REST          | pending debrief lessons stay private until explicit human approval; approval writes a hash-addressed review certificate before the irreversible promotion                  |
| checkpoint artifacts           | resumable workflow state is stored as a memory pointer plus a hash-addressed JSON artifact and verified before a later process continues                                   |
| self-learning                  | weak retrieval was inspected, fixed with memory/knowledge, and replayed through `selflearning_verify`; see below                                                           |
| datapacks                      | benchmark and demo use isolated synthetic datapacks; the default product deployment uses per-owner datapack isolation unless a shared synthetic demo is explicitly enabled |

## Explain one decision in two minutes

Example: the Wingman is asked, “She says cash cannot move this cycle. What should I ask for instead?”

1. **Input:** the live question and current counterpart are stored on the Wingman conversation.
2. **Retrieval:** `context_search` returns bounded memory, knowledge, and prior-turn hits rather than the full history; targeted `memory_search`/`knowledgebase_search` operations are also visible when used.
3. **Context that matters:** the title/cash sequencing lesson, VP sign-off constraint, and the “cash cannot move this cycle” playbook section.
4. **Reasoning recorded:** the turn explains that cash is a process constraint, so the user should preserve a dated cash path instead of conceding.
5. **Output:** a say-aloud question asking for the senior title now plus a dated cash review with VP sign-off criteria.
6. **Replay:** open **Shared memory — show your work** in the UI, then **Replay traced decisions**. The input, reasoning, output, agent identity, citations, and artifact hashes are visible without reading raw logs.
7. **Audit:** Debrief writes a hash-verified report plus a cross-agent audit artifact summarizing agents, traced turns, memories, artifacts, citations, retrieval quality, and a ten-distinct-decision operation matrix.

## Clean cross-agent demo episode

The judge-facing `/contextcon` page is backed by a dedicated synthetic demo datapack: `4d45f6a2-7780-4b11-86d2-ecca57b23acf`. This is the same isolated synthetic datapack used for the final benchmark measurement; unrelated synthetic counterpart memories are intentionally present as noise, while exact owner/counterpart metadata controls what Mettle admits into prompts. Ordinary product users still use per-owner datapacks. The demo owner alone can be pinned to this public fixture with `METTLE_CONTEXTCON_DATAPACK_ID`, avoiding a deployment-wide shared datapack.

The canonical episode was seeded and then run through the public backend API, not through a special judge-only graph path:

1. `backend/scripts/contextcon_seed_demo.py` wrote six Dana memory facts, sixteen unrelated noise memories, the two self-learning tactic memories, and indexed `negotiation-playbook.md` plus `live-tactics.md`.
2. `backend/scripts/contextcon_demo_episode.py` ran Coach → Opponent → Wingman → Debrief for the fixed Dana Whitfield scenario, then added six additional distinct Wingman tactical decisions.
3. `/meko/replay` reconstructed the trace across **4 agent conversations**, with agents `mettle:coach`, `mettle:debrief`, `mettle:opponent`, and `mettle:wingman`.
4. Newest-first deduplication yields **12 distinct production decisions**, and every one carries a granular decision trace. The matrix spans all four agents and preserves checkpointed resume runs as separate decision instances; token totals are provider-reported where the original trace recorded generation usage.
5. Coach and Debrief produced hash-addressed artifacts; artifact readbacks are SHA-256 verified locally.
6. A judge clicking **Run Wingman decision** appends another real Wingman turn. The page automatically refreshes replay after the decision so the new output can be inspected without a separate manual step.

Evidence files:

- episode summary: `docs/contextcon-demo-episode/summary.json`
- replay payload: `docs/contextcon-demo-episode/replay.json`
- seed/idempotency output: `docs/contextcon-demo-episode/seed.json`
- artifact verification summary: `docs/contextcon-demo-episode/artifact-verification.json`
- twelve-decision verification: `docs/contextcon-demo-episode/decision-matrix-verification.json`
- generated audit export: `docs/contextcon-demo-episode/audit-report.md`
- memory-promotion evidence: `docs/contextcon-demo-episode/memory-promotion.json`
- checkpoint/resume evidence: `docs/contextcon-demo-episode/checkpoint-resume.json`
- memory-on/off evidence: `docs/contextcon-demo-episode/memory-ablation.json`
- AMP availability evidence: `docs/contextcon-demo-episode/amp-availability-probe.json`
- YugabyteDB/YSQL audit evidence: `docs/contextcon-demo-episode/ysql/`

Reproduce against a configured backend:

```bash
cd backend
uv run python scripts/contextcon_seed_demo.py \
  --owner c_contextcon_demo \
  --datapack-id 4d45f6a2-7780-4b11-86d2-ecca57b23acf
uv run python scripts/contextcon_demo_episode.py \
  --base-url http://127.0.0.1:8123 \
  --owner c_contextcon_demo
```

## YugabyteDB/YSQL audit evidence

Direct AMP/YSQL inside the Meko datapack remains a verified blocker. To avoid inflating that limitation, Mettle uses a narrower and explicit pattern: **Meko stays the context/memory system of record, while a separate YugabyteDB/YSQL schema indexes structured audit evidence keyed back to Meko conversations, messages, artifacts, workflow stages, operation summaries, and token counts.** SQL is not a second memory write path.

The validation bundle in `docs/contextcon-demo-episode/ysql/` was generated against a real YugabyteDB engine:

- engine: `PostgreSQL 15.12-YB-2026.1.3.2-b0`
- source replay: **32 turns** across 4 agent conversations
- canonical audit rows: **12 decisions** — newest distinct decisions, with checkpointed Coach/Wingman workflow stages treated as separate decision instances
- operation coverage: **12/12 canonical decisions operation-traced**
- hash verification: **0 missing rows**, **0 evidence-hash mismatches**, `exact_hash_match: true`
- sync/run: `0821e7e47c24f6672d2ca4fe476d8631` / `cf86ead416691fed2d361d04f41b4ada7f44b14b1da321fbe35966085024e85b`
- fixed SQL evidence includes decisions by agent, a 12-row decision hash index, artifact references, checkpoint stages, and the latest sync run
- the JSON export includes the bounded canonical row payloads needed to recompute all 12 evidence hashes independently; `ysql/verify_hashes.py` reproduced **12/12** hashes with zero mismatches
- the JSON evidence and Markdown proof were written back into Meko as artifacts `c5d460d9ecec96cb0182cde5808188f342af563adda91409f643793d17378b51` and `5cddf8f2e99f1b6a5214a08e33b8186e81f32bdcdc99cecf85fbb3b7b3012da6`

The validation database was an isolated, loopback-only YugabyteDB instance in a disposable remote sandbox. That is intentional evidence validation, not a claim of a production-grade networked YugabyteDB deployment. The production judge page therefore publishes the immutable proof bundle and machine-readable export rather than pretending a central live SQL service exists. `POST /meko/ysql/sync` and `POST /meko/ysql/evidence` are implemented and owner-gated; they degrade cleanly unless `YSQL_AUDIT_DATABASE_URL` or `YUGABYTE_YSQL_URL` is configured.

Privacy boundary: the export is limited to approved owner scopes, currently only `c_contextcon_demo`. Ordinary Mettle user content is not copied into a central SQL audit database. The evidence bundle contains endpoint metadata but no database credentials.

Reproduce with a credential-bearing YSQL URL supplied only through the environment:

```bash
cd backend
YSQL_AUDIT_DATABASE_URL='postgresql://…' \
  uv run python scripts/contextcon_ysql_evidence.py \
  --base-url https://ungethe--mettle-agent.modal.run
cd ..
python docs/contextcon-demo-episode/ysql/verify_hashes.py
```

## Token-efficiency evidence

Final live benchmark: **10 baseline runs and 10 Meko runs**, four agents per run, same frozen input set, live Meko Cloud, live Fireworks `glm-5p3`, provider-reported usage, temperature 0.

| Metric                    | Baseline |     Meko |                       Result |
| ------------------------- | -------: | -------: | ---------------------------: |
| mean total tokens / run   |   44,067 |   10,278 |          **4.29× reduction** |
| mean input tokens / run   |   41,279 |    7,512 |          **5.49× reduction** |
| mean cost / run           | $0.07006 | $0.02269 |          **3.09× reduction** |
| mean quality (0–1 rubric) |    0.931 |    0.950 |   **+0.019**, no degradation |
| mean model latency        |   14.28s |   13.68s |          1.04× baseline/Meko |
| mean wall latency         |   14.36s |   26.93s |   Meko sync overhead visible |
| mean MCP operations       |        — |     27.6 | 0 transport/operation errors |

Artifacts:

- summary: `docs/contextcon-final-glm5p3-10x10/meko-token-benchmark.md`
- full per-run/call evidence: `docs/contextcon-final-glm5p3-10x10/meko-token-benchmark.json`

The wall-clock overhead is intentionally reported rather than hidden. Retrieval itself is bounded, but synchronous memory writes, artifact writes, audit reconstruction, and token tracking currently add network operations. Model latency is unchanged and slightly favors Meko; the product tradeoff is explicit in the benchmark methodology.

### Reproduce the benchmark

```bash
cd backend
uv run python scripts/benchmark_meko_tokens.py \
  --runs 10 \
  --owner c_contextcon_smoke_finalpath \
  --datapack-id 4d45f6a2-7780-4b11-86d2-ecca57b23acf \
  --skip-seed \
  --llm required \
  --input-cost-per-million 1.40 \
  --output-cost-per-million 4.40 \
  --out-dir ../docs/contextcon-final-glm5p3-10x10
```

Requirements: `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `MEKO_API_KEY`, and network access to Meko Cloud. A fresh run can omit `--datapack-id/--skip-seed`; the harness seeds a synthetic datapack idempotently. Do not use real counterpart data.

## Self-learning loop evidence

Meko's self-learning tab flagged the live Wingman cash-constraint query as weak coverage:

- original logged search: **low**, best score **0.37**
- query: “She says cash cannot move this cycle. What should I ask instead of conceding?”

The fix was iterative and visible:

1. Added a focused **When cash cannot move this cycle** section to `backend/knowledge/negotiation-playbook.md` and reindexed it.
2. Added a debrief lesson memory capturing the title-now/dated-cash sequencing.
3. Added a tighter live-tactics memory phrased as the actual say-aloud response.
4. Added `backend/knowledge/live-tactics.md` and indexed it.
5. Replayed the saved search with `selflearning_verify`.

Final verification:

- before latest run: **mid**, best score **0.6684**
- after `live-tactics.md`: **mid**, best score **0.6758**
- outcome reported by Meko: **improved**
- top result: the new `live-tactics.md` knowledge chunk
- original-to-final movement: **0.37 → 0.6758** (+0.3058)

This did not reach the high band, and we are reporting that honestly. It still demonstrates the full loop: weak search → diagnosed coverage gap → memory and knowledge additions → replay verification → ranked evidence showing the new artifacts in use. Structured evidence: `docs/contextcon-selflearning-verify.json`. The idempotent operational script is `backend/scripts/meko_selflearning_fix_wingman.py`.

## Post-publication competitive-risk implementation

Competitive research after publication identified several high-value gaps. They have now been addressed in the current implementation, with synthetic evidence stored in the demo datapack and exported under `docs/contextcon-demo-episode/`:

| Risk                            | Current status and evidence                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| granular per-decision traces    | **Implemented.** New turns carry bounded retrieval operations, memory/artifact writes, workflow metadata, citations, and provider-reported token usage. Production newest-first deduplication shows **12 distinct decisions, all with decision traces**; see `decision-matrix-verification.json`.                                                                                                                               |
| 12-decision audit report        | **Implemented.** `/meko/audit` generated `contextcon-audit-salary-review.md`, hash `405312a40dfb61624ceeb02ddafc9a513e130eaa057bd3ea6cc5583f6e29b6bf`, SHA-256 verified on readback. It contains a twelve-row distinct-decision operation matrix.                                                                                                                                                                               |
| human-approved memory promotion | **Implemented and verified.** Pending synthetic lessons are listed through `/meko/learnings`; explicit approval writes a review certificate then calls `/promote-memories`. Memory `2f8184bf-df8d-4936-98ea-28e6bebd9edf` was promoted, review certificate hash `9629f29a5bd9295e9859dd903a2e00b1e8ac2919ad27883cc04eab7fe4255e94`, and the datapack reported `collective_memory_count: 1`.                                     |
| checkpoint/resume               | **Implemented and demonstrated.** Run `contextcon-resume-test-b22acb` checkpointed Coach as artifact `1b362272af04fb571598785cfd41e87d06f86822a739ab7829c2fde2f0df08e4`, exited before Wingman, verified that artifact in a second process, and completed Wingman with completion artifact `37c6ecdeb5a528b3a720a71908ef74104422e06458496e638088a6df696c6c05`. Replay marks both turns with `workflow_run_id`/`workflow_stage`. |
| memory-on/off causality         | **Implemented.** `/meko/memory-ablation` runs the fixed input with shared memory versus ephemeral no-memory mode. Comparison artifact `9c2d4f68cd10ccabb684dd9d571f45f284e0098a3279a4ee0e9170a1ecc67440` is hash-verified; memory-on used six memories and two knowledge chunks, while memory-off performed no retrieval/writeback.                                                                                             |
| AMP/YSQL in datapack            | **Verified blocker, not claimed.** The authenticated owner can read the datapack, but AMP discovery endpoints returned not-found and no YSQL connection fields were exposed. Probe artifact `13fa92cc964497709683ca352f9a898883bafde3063f43171546368b6f348671` records the negative evidence. Neon Postgres remains separate product infrastructure.                                                                            |
| external YugabyteDB/YSQL audit  | **Implemented as validated evidence.** A real YugabyteDB 2026.1.3.2 engine indexed 12 canonical synthetic decisions from 32 replay turns with 0 missing rows and 0 evidence-hash mismatches. Checkpoint stages, artifact references, per-agent token totals, and fixed SQL queries are exported under `docs/contextcon-demo-episode/ysql/`; implementation is owner-gated and does not copy ordinary user content.              |
| real-user impact                | **Still blocked.** The only legitimate path is a genuine, consented, non-sensitive product use that the participant agrees may be summarized; seeded or self-congratulatory usage would not be credible impact evidence. No such artifact exists yet, so public evidence remains synthetic.                                                                                                                                     |

The interactive judge page exposes the operation timeline, memory comparison, pending-lesson review/promotion, audit generation, and the YugabyteDB/YSQL validation evidence. Interactive mutation paths remain fixed-input and rate-limited.

## Privacy and data posture

- Dana Whitfield / Meridian Labs is synthetic benchmark data.
- No real salary threads, patient data, or financial-planning data are used.
- Owner, scenario, counterpart, role, product, and verification metadata are explicit on memories and conversations.
- Exact counterpart memories are filtered client-side because Meko does not yet expose server-side metadata filters; unmarked auto-extracted memories are not admitted into Mettle's prompt context.
- Debrief memory writes are fail-closed for commitments: no verbatim transcript quote, no durable commitment memory.
- The frontend exposes the evidence trail to the user rather than hiding memory use.

## Pre-existing-work disclosure

Mettle existed before ContextCon as a conversation-agent product. The ContextCon-specific work is the new shared-context layer and evidence surface: Meko retrieval, agent-attributed conversation traces, memory writeback, artifact verification, cross-agent replay, audit report generation, YugabyteDB/YSQL audit indexing, token instrumentation, benchmark harness, self-learning remediation, and this documentation. The submission does not represent the pre-existing product alone as new hackathon work.

## Operational notes for judges

- Live product: `https://mettle-xi.vercel.app`
- Judge evidence page: `https://mettle-xi.vercel.app/contextcon`
- Backend currently expected at `https://ungethe--mettle-agent.modal.run`
- Backend endpoints: `POST /meko/status`, `POST /meko/replay`, `POST /meko/artifact`, `POST /meko/audit`, `POST /meko/learnings`, `POST /meko/promote`, `POST /meko/memory-ablation`, `POST /meko/ysql/sync`, `POST /meko/ysql/evidence`
- Production verification on 2026-12-22 returned 32 turns across 4 agent conversations, including visible Coach `coach_complete` and Wingman `wingman_resumed` workflow stages; newest-first deduplication yielded 12 distinct decisions, all operation-traced; audit, promotion, checkpoint, comparison, AMP-probe, and YugabyteDB/YSQL proof artifacts were found and SHA-256 verified. After repeated judge-control exercise, the live replay window was widened to 50 source turns; the UI now distinguishes the immutable 32-turn canonical SQL episode from later history and prefers exact canonical SQL trace timestamps for duplicate decision rows
- UI evidence panel: **Shared memory — show your work** in Coach/Rehearse/Debrief flows
- Tests: `cd backend && uv run pytest -q`
- Benchmark uses Fireworks `accounts/fireworks/models/glm-5p3`; product model selection remains configurable through `OPENAI_MODEL`/`OPENAI_BASE_URL`

## Submission assets

- presentation PDF release asset: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-remembered-presentation.pdf
- demo video: https://www.youtube.com/watch?v=NJlENYAfmac (2:14 as displayed by YouTube; 133.2s rendered, unlisted, narration included)
- demo video release asset: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-remembered-demo.mp4
- refreshed demo MP4 verification: SHA-256 `526b058749cff8b06d0214a30e954a6b62ab87afe2291dd459113389bcd44617`, 34,243,168 bytes, 1920×1080 at 30 fps
- regenerated presentation PDF verification: SHA-256 `cfc1b8bf982b0da4770f57b5e94f9b278bbd9a31edb6627342b98f0c7788c979`, 1,081,563 bytes
- media source bundle: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-contextcon-media-source.zip
- presentation source: `docs/contextcon-submission/presentation.html` (regenerated with a competitive-risk hardening slide after publication)
- demo script: `docs/contextcon-submission/demo-script.md`
- HackerEarth submission record: `docs/contextcon-submission/hackerearth-submission.md`
- competitive analysis and post-publication improvement priorities: `docs/contextcon-competitive-analysis.md`
- Editframe video source and narration segments: `video/`; download and extract the media source bundle into `video/src/assets/` to regenerate the video locally

## Submission checklist

- [x] push the final public branch and confirm the live deployment uses this build
- [x] record the under-five-minute demo video
- [x] prepare the presentation upload
- [x] submit with theme **Show Your Work** and include the benchmark artifacts as documentation — published Dec 21, 2026 as **Mettle Remembered**
- [x] disclose the pre-existing Mettle base in the submission text
