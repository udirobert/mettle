# Mettle shared-context audit

Generated: `2026-12-22T02:36:10.361204+00:00`
Datapack: `4d45f6a2-7780-4b11-86d2-ecca57b23acf` (mettle-contextcon-2e40db1e-f1ab76aaf1)

## Trace-data summary

- Agents with stored conversations: **4** (mettle:coach, mettle:debrief, mettle:opponent, mettle:wingman)
- Stored decision turns: **32**
- LLM/token observations attached to traces: **96**
- Durable memories in the datapack: **90**
- Memories exactly attributable to this owner/counterpart trace: **31**
- Knowledge chunks: **22**
- Hash-verified artifacts referenced in this run: **0**

## Retrieval quality and self-learning

- Retrieval searches observed by Meko self-learning: **62**
- High-quality retrieval share: **44%** (potential 100%)
- Open improvement loop(s): **add_context**

## Why this is shared memory, not a mirror

Each Mettle mode writes with its own agent id (`mettle:scout`, `mettle:coach`, `mettle:opponent`, `mettle:wingman`, `mettle:debrief`) into the same owner-scoped datapack. Memory recall searches that datapack across agents: the live smoke path wrote a Dana commitment as Debrief and retrieved it as Coach. Conversations stay agent-attributed so every decision keeps its own trace.

## Decision breadcrumb sample

- No state breadcrumbs were present when this report was generated.

## Cross-agent replay excerpt

Reconstructed 32 traced turn(s) across 4 agent(s), newest last:

### opponent — 2026-12-21 20:20:29.585000+00:00
- Input: The scope has expanded beyond my level: I own the roadmap, the cross-functional launch, and the team-health operating rhythm.
- Output: Owning it and delivering on it are different things. The team-health metrics you promised after the March review never landed. Why should I count that rhythm as scope when I have no evidence it exists?

And the roadmap — how much of that is decision rights versus execution? Give me the numbers: team size, budget, what you've shipped this half.
- Why: Stayed in character as Dana Whitfield, pressing unresolved concerns rather than coaching the user; 12 shared-context item(s) were available to condition the persona.

### wingman — 2026-12-21 20:20:32.746000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash cannot move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — with the VP sign-off criteria and the evidence you need from me?" Do not accept the title alone; the March metrics debt means she'll want proof, so offer to deliver the team-health numbers as the named evidence for that review.
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### debrief — 2026-12-21 20:20:36.961000+00:00
- Input: Debrief the conversation conversation with Dana Whitfield.
- Output: - Dana committed to send the leveling rubric by Friday.
- You committed to send the updated scope and impact summary within 24 hours.
- Open objection: Dana challenged the team-health operating rhythm as scope, stating "the team-health metrics you promised after the March review never landed" — this evidence debt remains unresolved.
- Open objection: Dana questioned whether roadmap ownership is decision rights or execution and asked for numbers on team size, budget, and what you shipped this half — not yet provided.
- Dana stated "cash cannot move this cycle," leaving the $185k base and any dated cash review unconfirmed.
- The proposed play — confirming the senior title now with a dated wri…
- Why: The debrief separated open lessons from commitments and kept only 2 commitment(s) backed by verbatim transcript quotes. Those verified outcomes are what later agents may treat as durable memory.

### wingman — 2026-12-21 20:23:42.532000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — with the VP sign-off criteria and the evidence you need from me?" Don't accept the title alone as a substitute for cash; it's your proof of senior scope, not the settlement. If she hesitates on the date, ask her directly: "What has to be true, and by when, for the $185k to be approved?"
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 21:51:35.105000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — with the VP sign-off criteria and the evidence you need from me?" Title is easier for Dana to move than cash, so take it now, but don't let it substitute for the $185k — the dated, written cash path is the non-negotiable piece.
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 22:14:16.896000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — with the VP sign-off criteria and the evidence you need from me?" Title is easier for Dana to move than cash, so take it now but don't let it substitute for the $185k — the dated, written cash path is the non-negotiable piece, especially after two cycles of "next time."
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 22:15:12.106000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — including the VP sign-off criteria and the evidence you need from me?" Title is the easier move for her, so don't trade it away without that dated cash path.
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 22:17:50.944000+00:00
- Input: She says cash cannot move this cycle. What should I ask for instead of conceding?
- Output: Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the compensation cycle closes — including the VP sign-off criteria and the evidence you need from me?" Title is the easier move for her, so don't trade it away without that dated cash path.
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

## Distinct-decision operation matrix

| # | Agent | Decision input | Retrieval | Memory/artifact writes | Tokens |
|---:|---|---|---|---|---|
| 1 | wingman | She says cash cannot move this cycle. What should I ask for instead of conceding? | context_search:8; knowledgebase_search:2 | — | 1159 |
| 2 | debrief | Debrief the conversation conversation with Dana Whitfield. | 0 citation id(s) | memory_add; artifact_put | 751 |
| 3 | opponent | The scope has expanded beyond my level: I own the roadmap, the cross-functional launch, and the team-health operating rhythm. | context_search:60; knowledgebase_search:2 | — | 1346 |
| 4 | coach | Prepare A long-deferred raise: $185k base and the senior title, after two cycles of 'next time. with Dana Whitfield. | context_search:60; knowledgebase_search:3 | artifact_put | 2636 |
| 5 | wingman | She goes quiet after I name $185k. What should my next sentence be? | context_search:51; knowledgebase_search:1 | — | 1234 |
| 6 | wingman | She wants VP sign-off before any cash movement. What exactly should I ask her to put in writing? | context_search:54; knowledgebase_search:1 | — | 1594 |
| 7 | wingman | She asks why this review is different from the March conversation. What should I say? | context_search:52; knowledgebase_search:2 | — | 1335 |
| 8 | wingman | She offers a title change with no date for compensation review. Should I accept it? | context_search:51; knowledgebase_search:1 | — | 1304 |
| 9 | wingman | She says the posted band stops at my current level. How do I reopen leveling without sounding abrasive? | context_search:50; knowledgebase_search:1 | — | 1260 |
| 10 | wingman | She questions whether the team-health operating rhythm is really owned by me. What proof should I offer? | context_search:51; knowledgebase_search:1 | — | 1297 |
| 11 | wingman | She says cash cannot move this cycle. What should I ask for instead of conceding? | context_search:52; knowledgebase_search:2 | — | — |
| 12 | coach | Prepare A long-deferred raise: $185k base and the senior title, after two cycles of 'next time. with Dana Whitfield. | context_search:61; knowledgebase_search:3 | artifact_put | — |

Operation-granular traces are present for **12** of these distinct decision(s).

## YugabyteDB/YSQL validation export

Meko remains the context and memory system of record. A separate YugabyteDB/YSQL audit index was validated against the newest distinct synthetic decisions without becoming a second memory write path.
- Engine: `PostgreSQL 15.12-YB-2026.1.3.2-b0 on x86_64-pc-linux-gnu, compiled by clang version 21.1.1 (https://github.com/yugabyte/llvm-project.git efca861cc42178cc4c555d605b36c79d7d121cc1), 64-bit`
- Sync/run: `0821e7e47c24f6672d2ca4fe476d8631` / `cf86ead416691fed2d361d04f41b4ada7f44b14b1da321fbe35966085024e85b`
- Canonical decisions indexed: **12** from **32** replayed turns
- Hash verification: **0 missing**, **0 mismatched**, exact match **True**
- JSON evidence artifact: `c5d460d9ecec96cb0182cde5808188f342af563adda91409f643793d17378b51`
- Markdown proof artifact: `5cddf8f2e99f1b6a5214a08e33b8186e81f32bdcdc99cecf85fbb3b7b3012da6`
- Exported SQL schema, fixed queries, results, and reproduction steps: `docs/contextcon-demo-episode/ysql/`

This is a validated external audit export, not a claim that Meko Cloud currently exposes AMP/YSQL inside the datapack. The export is owner-gated to the synthetic demo owner; ordinary user content is not copied into a central SQL audit database.

## Memory writes by agent

- `mettle:coach`: 1
- `mettle:debrief`: 22
- `mettle:opponent`: 1
- `mettle:wingman`: 7

## Evidence and privacy boundary

- Debrief promotes only quote-verified transcript lines to commitment memory.
- Debrief lessons remain explicitly labeled as lessons, not verified commitments.
- Scout records triage decisions without storing the raw forwarded thread.
- Explicit memory rows carry exact `counterpart_key` metadata. Meko can also extract asynchronous learnings without copying that metadata, so read/forget operations enumerate only conversations whose stored owner/counterpart metadata matches exactly.
- Counterpart forgetting removes exact memory rows (including extracted learnings) and exact conversation traces. Meko's MCP surface currently has no artifact-delete operation, so hash-addressed artifacts are a documented retention boundary.
- The default deployment uses one datapack per hashed Mettle owner. `MEKO_DATAPACK_ID` or `METTLE_MEKO_SHARED_DEMO=1` is an explicit synthetic-demo override, not the multi-user production default.

Generated from live Meko datapack trace data; inspect the linked datapack in the Meko portal for the underlying conversations, memory rows, artifacts, and token observations.
