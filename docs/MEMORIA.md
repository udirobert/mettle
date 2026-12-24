# Memoria bounty × ContextCon dual-entry plan

> Drafted 2026-12-23. Single source of truth for the Memoria bounty entry and
> its optional weave-in to the ContextCon submission. Do not restate this plan
> elsewhere; link here.

## The two deadlines

| Event                                                                              | Deadline                                                               |
| ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Memoria bounty (40M $MEMORIA, first-valid-submission-wins, 7-day window per claim) | **Jan 13, 2027 12:00 UTC**                                             |
| ContextCon submissions close                                                       | **Jan 17, 2027** (~11:59 PM PT / Jan 18 ~17:30 UTC; judging Jan 18–24) |

One build serves both: build the Memoria integration once, submit to the
bounty by Jan 13, then update the published ContextCon submission with
signed-receipt evidence before Jan 17. Working backwards, the integration
must be done by ~Jan 10.

## Memoria in one paragraph

Memoria (memoriaagent.site) is a hosted, signed, permissioned memory service
for agents. MCP endpoint `https://www.memoriaagent.site/mcp`, Bearer API key,
thirteen tools (`save_memory`, `find_memory`, `get_receipt`, …). Every memory
is signed Ed25519 server-side; receipts add a Merkle proof batched hourly onto
Robinhood Chain and verify **offline** with `receipts.py verify <file>` /
`memoria-agent receipt verify` (npm CLI). Official coverage today: Claude
Code, Claude Desktop, Cursor, VS Code, plain Python agents.

## Lane choice: Framework Starter Integration (6M $MEMORIA, 1 winner)

Primary target is Category 1 lane 1 — "framework not officially covered".
**LangGraph** is not officially covered, and Mettle is a LangGraph product.
The entry: **`mettle-memoria`**, a standalone MIT repo containing:

1. A LangGraph memory-tool integration for Memoria (tool node wrapping
   `save_memory` / `find_memory` / `get_receipt` over the MCP client, plus a
   memory-augmented chat agent graph).
2. The demo wedge: **counterpart memory** — Mettle's exact product loop in
   miniature. Session 1: debrief of a negotiation, commitments saved to
   Memoria. Process restarts. Session 2: the agent recalls prior commitments
   before coaching. Receipts are fetched and verified offline.
3. Cross-run memory testing: scripted two-process test (`pytest`) proving
   save → restart → recall, with receipt files committed as evidence.
4. `memoria-agent receipt verify` output committed per memory.

The same repo doubles as a valid **Build Lane Demo Agent** entry (5M, 2
winners) if the Framework Starter slot is taken: it is a small useful agent,
saves in one session, recalls in another, public repo, runnable code, README,
receipts, `<2min` demo video. Decide claim order when slots open — Framework
Starter first (single winner, bigger prize, more contested).

Secondary cheap lane, later: **Unlisted MCP Client Setup Guide** (4M each) —
Windsurf or Cline are explicitly unlisted examples. Low effort; only if the
main build lands early.

## Why additive to Mettle (not a fork, not a memory replacement)

- Mettle stays exactly as submitted to ContextCon. Nothing in
  `backend/context/`, `backend/graph/state.py`, the memory-promotion paths,
  or the `/mcp`/`/webmcp` tool contracts changes before judging.
- The weave-in, if done, is a **sidecar attestation layer**: when
  `record_debrief` (backend/context/memory.py) persists commitments, a
  Memoria receipt signs the fact externally. Receipt IDs live **outside** the
  canonical evidence hash chain — same pattern as
  `docs/contextcon-demo-episode/ysql/` (a new artifact directory, new section
  in the submission, no edits to existing evidence files).
- In ContextCon judging terms: Meko usage (30%) is untouched; the receipts
  strengthen "Show Your Work" with third-party-signed, chain-anchored,
  independently verifiable proof — the same shape of evidence as the YSQL
  audit index, but cryptographic rather than relational.

## Evidence discipline

1. Synthetic data only (the Dana scenario fixtures; nothing real goes to a
   third-party hosted service).
2. Receipts are committed as files + verification transcripts, not described.
3. `memoria-agent receipt verify` output is pasted verbatim into submission
   evidence.
4. Never claim the integration works from configuration — verify a real
   save/restart/recall/verify loop end to end.
5. MIT license in the bounty repo (Mettle is already MIT).

## Prerequisites that need the owner (blockers)

1. **Memoria API key** — sign up at memoriaagent.site with email; key is
   shown once. The public demo keys are read-only (`find_memory` only), so
   development can start against them but receipts need a real account.
2. **Holder eligibility** — the wallet claiming the bounty must hold
   ≥400,000 $MEMORIA at both claim time and payout. Check/handle before
   claiming a slot.
3. **Claim a slot** — bounty claims open Dec 23 12:00 UTC; first valid
   submission wins.

## Build order — status 2026-12-23

1. ~~Scaffold `mettle-memoria` repo (MIT, uv, pytest).~~ done
2. ~~Memoria MCP client wrapper + receipt verify~~ done — read AND write paths
   proven live on the persidian/main account.
3. ~~LangGraph demo agent~~ done — session 1 saved 6 signed memories,
   fresh-process session 2 recalled them, answer grounded in verified memory.
4. ~~Cross-run test harness~~ done — pytest passed 34.5s; transcript committed.
5. ~~README + demo video script~~ done (`docs/DEMO_VIDEO.md` in the repo).
   Public repo: https://github.com/thisyearnofear/mettle-memoria
   All 18 receipts pass every offline check incl. the Robinhood Chain anchor
   (batch 7); transcripts committed under `evidence/transcripts/`.
6. NEXT — user actions: buy ≥400k $MEMORIA (eligibility) + small credit
   top-up (account hit 0 actions after a duplicate capture re-run — ~$1
   covers the video re-runs), connect wallet on /bounties, claim Framework
   Starter slot, submit. Submission = pre-filled GitHub issue opened from
   the bounties page.
7. THEN — record the <2min demo video (needs ~8 actions), optionally weave
   receipt evidence into the ContextCon submission before Jan 17.
8. Optional later lanes: Windsurf/Cline MCP setup guide; the anyio
   cancel-scope gotcha in `memoria_langchain.py` is raw material for the
   docs-fixes lane.

## ContextCon update gate

Only update the published HackerEarth submission when: (a) the bounty entry
is submitted, (b) the receipt evidence is reproducible end-to-end, and (c)
before Jan 17. If any of those slip, the ContextCon entry stays as-is — it is
already published and complete on its own terms.
