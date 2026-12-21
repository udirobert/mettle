# HackerEarth submission record — Mettle Remembered

Status: **published** on HackerEarth under Challenge 7, **Show Your Work**, on 2026-12-21. This file preserves the source content used for the published submission so later edits can be compared against it.

## Theme

**Show Your Work**

## Project title

**Mettle Remembered**

## Short description

Five conversation agents share one durable Meko context layer — and every recommendation can be replayed to the exact memory, knowledge, artifact, reasoning, and token cost that shaped it.

## Video URL

https://www.youtube.com/watch?v=g1J5i083GmQ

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
4. inspect citation ids and artifact hashes;
5. verify a hash-addressed Coach artifact by reading back and checking its SHA-256 bytes.

The demo endpoint is deliberately fixed-input and rate-limited. It does not accept free-form judge input.

### How Meko is used

Mettle uses the context layer as more than a cache:

- **Conversations:** every agent turn is stored with input, output, reasoning, plan, scenario, counterpart, and role metadata.
- **Memory:** quote-verified commitments, counterpart preferences, objections, debrief lessons, and process constraints are shared across agents.
- **Knowledge:** negotiation playbooks and live tactics are indexed once and selectively retrieved rather than pasted into every prompt.
- **Artifacts:** Coach council briefs, Debrief reports, and audit reports are hash-addressed and verified locally on readback.
- **Decision traces:** `/meko/replay` reconstructs the bounded cross-agent input → reasoning → output chain.
- **Token accounting:** provider-reported input/output token usage is attached to turns with `track_token_usage`.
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

### Privacy and evidence posture

- Dana Whitfield and Meridian Labs are synthetic.
- No real salary threads or sensitive user data are used in the public demo.
- Debrief commitment writes are fail-closed: no verbatim transcript quote, no durable commitment memory.
- Exact owner/counterpart metadata controls what is promoted into prompts.
- The product remains fail-open when Meko is unavailable.

### Pre-existing-work disclosure

Mettle existed before ContextCon as a conversation-agent product. The ContextCon-specific work is the shared Meko context layer and evidence surface: retrieval, agent-attributed conversation traces, memory writeback, artifact verification, cross-agent replay, audit generation, token instrumentation, the benchmark harness, self-learning remediation, deployment isolation, and documentation. The submission does not represent the pre-existing product alone as new hackathon work.

## Judge quick path

1. Open https://mettle-xi.vercel.app/contextcon.
2. Click **Run Wingman decision** and wait for the recommendation.
3. Let replay refresh automatically, or click **Replay traced decisions**.
4. Inspect one Wingman turn: input, recorded reasoning, output, citations.
5. Click **Verify artifact hash** on the Coach or Debrief turn.
6. Check the benchmark table and linked raw artifacts.
