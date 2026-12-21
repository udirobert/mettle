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
| decision traces                | `/meko/replay` reconstructs input → reasoning → output across agents; the UI exposes it as “Replay traced decisions”                                                       |
| knowledge base                 | `backend/knowledge/negotiation-playbook.md` and `backend/knowledge/live-tactics.md` are indexed once and selectively retrieved                                             |
| artifacts                      | Coach council briefs, Debrief reports, and audit reports are hash-addressed; readback verifies SHA-256 locally                                                             |
| `track_token_usage`            | provider-measured input/output tokens are attached to each agent turn                                                                                                      |
| self-learning                  | weak retrieval was inspected, fixed with memory/knowledge, and replayed through `selflearning_verify`; see below                                                           |
| datapacks                      | benchmark and demo use isolated synthetic datapacks; the default product deployment uses per-owner datapack isolation unless a shared synthetic demo is explicitly enabled |

## Explain one decision in two minutes

Example: the Wingman is asked, “She says cash cannot move this cycle. What should I ask for instead?”

1. **Input:** the live question and current counterpart are stored on the Wingman conversation.
2. **Retrieval:** `context_search` returns bounded memory, knowledge, and prior-turn hits rather than the full history.
3. **Context that matters:** the title/cash sequencing lesson, VP sign-off constraint, and the “cash cannot move this cycle” playbook section.
4. **Reasoning recorded:** the turn explains that cash is a process constraint, so the user should preserve a dated cash path instead of conceding.
5. **Output:** a say-aloud question asking for the senior title now plus a dated cash review with VP sign-off criteria.
6. **Replay:** open **Shared memory — show your work** in the UI, then **Replay traced decisions**. The input, reasoning, output, agent identity, citations, and artifact hashes are visible without reading raw logs.
7. **Audit:** Debrief writes a hash-verified report plus a cross-agent audit artifact summarizing agents, traced turns, memories, artifacts, citations, and retrieval quality.

## Clean cross-agent demo episode

The judge-facing `/contextcon` page is backed by a dedicated synthetic demo datapack: `4d45f6a2-7780-4b11-86d2-ecca57b23acf`. This is the same isolated synthetic datapack used for the final benchmark measurement; unrelated synthetic counterpart memories are intentionally present as noise, while exact owner/counterpart metadata controls what Mettle admits into prompts. Ordinary product users still use per-owner datapacks. The demo owner alone can be pinned to this public fixture with `METTLE_CONTEXTCON_DATAPACK_ID`, avoiding a deployment-wide shared datapack.

The canonical episode was seeded and then run through the public backend API, not through a special judge-only graph path:

1. `backend/scripts/contextcon_seed_demo.py` wrote six Dana memory facts, sixteen unrelated noise memories, the two self-learning tactic memories, and indexed `negotiation-playbook.md` plus `live-tactics.md`.
2. `backend/scripts/contextcon_demo_episode.py` ran Coach → Opponent → Wingman → Debrief for the fixed Dana Whitfield scenario.
3. `/meko/replay` reconstructed **4 turns across 4 agent conversations**, with agents `mettle:coach`, `mettle:debrief`, `mettle:opponent`, and `mettle:wingman`.
4. Coach and Debrief produced hash-addressed artifacts; the Coach artifact readback was SHA-256 verified locally.
5. A judge clicking **Run Wingman decision** appends another real Wingman turn. The page automatically refreshes replay after the decision so the new output can be inspected without a separate manual step.

Evidence files:

- episode summary: `docs/contextcon-demo-episode/summary.json`
- replay payload: `docs/contextcon-demo-episode/replay.json`
- seed/idempotency output: `docs/contextcon-demo-episode/seed.json`
- artifact verification summary: `docs/contextcon-demo-episode/artifact-verification.json`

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

## Post-publication improvement areas

The published submission is accurate for the build described here. Competitive research after publication identified several high-value improvements that are **not yet implemented and are not claimed as existing product behavior**: more granular per-decision traces, human-approved promotion of lessons into collective memory, AMP/YSQL-in-datapack evidence, checkpoint/resume from Meko state, and a judge-facing memory-on/off comparison. See `docs/contextcon-competitive-analysis.md` for the evidence and priority order.

## Privacy and data posture

- Dana Whitfield / Meridian Labs is synthetic benchmark data.
- No real salary threads, patient data, or financial-planning data are used.
- Owner, scenario, counterpart, role, product, and verification metadata are explicit on memories and conversations.
- Exact counterpart memories are filtered client-side because Meko does not yet expose server-side metadata filters; unmarked auto-extracted memories are not admitted into Mettle's prompt context.
- Debrief memory writes are fail-closed for commitments: no verbatim transcript quote, no durable commitment memory.
- The frontend exposes the evidence trail to the user rather than hiding memory use.

## Pre-existing-work disclosure

Mettle existed before ContextCon as a conversation-agent product. The ContextCon-specific work is the new shared-context layer and evidence surface: Meko retrieval, agent-attributed conversation traces, memory writeback, artifact verification, cross-agent replay, audit report generation, token instrumentation, benchmark harness, self-learning remediation, and this documentation. The submission does not represent the pre-existing product alone as new hackathon work.

## Operational notes for judges

- Live product: `https://mettle-xi.vercel.app`
- Judge evidence page: `https://mettle-xi.vercel.app/contextcon`
- Backend currently expected at `https://ungethe--mettle-agent.modal.run`
- Backend endpoints: `POST /meko/status`, `POST /meko/replay`, `POST /meko/artifact`
- Production verification on 2026-12-21: the judge page returned 200; replay returned 10 turns across 4 agent conversations; the Coach artifact readback was found and SHA-256 verified
- UI evidence panel: **Shared memory — show your work** in Coach/Rehearse/Debrief flows
- Tests: `cd backend && uv run pytest -q`
- Benchmark uses Fireworks `accounts/fireworks/models/glm-5p3`; product model selection remains configurable through `OPENAI_MODEL`/`OPENAI_BASE_URL`

## Submission assets

- presentation PDF release asset: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-remembered-presentation.pdf
- demo video: https://www.youtube.com/watch?v=g1J5i083GmQ (2:06, unlisted, narration included)
- demo video release asset: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-remembered-demo.mp4
- media source bundle: https://github.com/udirobert/mettle/releases/download/contextcon-submission-v1/mettle-contextcon-media-source.zip
- presentation source: `docs/contextcon-submission/presentation.html`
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
