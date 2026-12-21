# Mettle shared-context audit

Generated: `2026-12-21T20:23:22.282519+00:00`
Datapack: `4d45f6a2-7780-4b11-86d2-ecca57b23acf` (mettle-contextcon-2e40db1e-f1ab76aaf1)

## Trace-data summary

- Agents with stored conversations: **4** (mettle:coach, mettle:debrief, mettle:opponent, mettle:wingman)
- Stored decision turns: **27**
- LLM/token observations attached to traces: **81**
- Durable memories in the datapack: **90**
- Memories exactly attributable to this owner/counterpart trace: **31**
- Knowledge chunks: **22**
- Hash-verified artifacts referenced in this run: **0**

## Retrieval quality and self-learning

- Retrieval searches observed by Meko self-learning: **57**
- High-quality retrieval share: **47%** (potential 100%)
- Open improvement loop(s): **add_context**

## Why this is shared memory, not a mirror

Each Mettle mode writes with its own agent id (`mettle:scout`, `mettle:coach`, `mettle:opponent`, `mettle:wingman`, `mettle:debrief`) into the same owner-scoped datapack. Memory recall searches that datapack across agents: the live smoke path wrote a Dana commitment as Debrief and retrieved it as Coach. Conversations stay agent-attributed so every decision keeps its own trace.

## Decision breadcrumb sample

- No state breadcrumbs were present when this report was generated.

## Cross-agent replay excerpt

Reconstructed 27 traced turn(s) across 4 agent(s), newest last:

### wingman — 2026-12-21 20:19:03.440000+00:00
- Input: She asks why this review is different from the March conversation. What should I say?
- Output: Say: "March was a promise; this is a delivery plan — the team-health metrics land on your desk by Friday, and I'll walk you through the roadmap and launch impact numbers in the same brief." Then immediately voice the fallback: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review with VP sign-off criteria in writing before the cycle closes?" Don't let her 'why is this different' question pass without the title-plus-dated-cash ask on the table.
- Why: Answered the immediate question with a say-out-loud response, using 8 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 20:19:07.590000+00:00
- Input: She wants VP sign-off before any cash movement. What exactly should I ask her to put in writing?
- Output: Ask her to put in writing: (1) the senior title confirmed now, (2) a dated cash review before the compensation cycle closes, (3) the named VP sign-off criteria and the specific evidence brief she needs — scope, decision rights, shipped impact, and the team-health metrics. Say: "If cash can't move this cycle, can we confirm the senior title now and put a dated cash review in writing before the cycle closes, including the VP sign-off criteria and the evidence you need from me?" That makes the title proof of senior scope, not a substitute for the $185k.
- Why: Answered the immediate question with a say-out-loud response, using 10 selectively recalled shared-context item(s) instead of replaying the whole history.

### wingman — 2026-12-21 20:19:11.563000+00:00
- Input: She goes quiet after I name $185k. What should my next sentence be?
- Output: Say: "Understood on cash — then let's lock the senior title now, and put a dated cash review in writing before this cycle closes, with the VP sign-off criteria named." Then, on the metrics: "The team-health metrics slipped — that's on me; I'll have them on your desk by Friday, and the roadmap and launch numbers are in the brief I'll send you today." Don't concede the title without that dated cash path.
- Why: Answered the immediate question with a say-out-loud response, using 7 selectively recalled shared-context item(s) instead of replaying the whole history.

### debrief — 2026-12-21 20:19:18.694000+00:00
- Input: Debrief the conversation conversation with Dana Whitfield.
- Output: - Dana committed: "I will send the leveling rubric by Friday" — hold her to this date.
- You promised: "I will send the updated scope and impact summary within 24 hours" — this is now the critical deliverable, since Dana said the March metrics "never landed on my desk."
- Open objection: Dana challenged ownership claims — "Why should I believe you own something I can't see?" — the team-health metrics gap remains unresolved until your 24-hour summary lands.
- Open objection: Dana demanded impact over responsibilities — "show me impact, not responsibilities. What changed in the numbers because you own them?" — your summary must lead with quantified outcomes, not scope.
- Open objection: Dana…
- Why: The debrief separated open lessons from commitments and kept only 2 commitment(s) backed by verbatim transcript quotes. Those verified outcomes are what later agents may treat as durable memory.

### coach — 2026-12-21 20:20:24.271000+00:00
- Input: Prepare A long-deferred raise: $185k base and the senior title, after two cycles of 'next time. with Dana Whitfield.
- Output: Opening strategy: Skip 'I'm not here on promises' — it accuses her while you're the one holding the broken commitment. Instead, one line owning the March slip, then immediately hand her the pen: 'How do you see the scope of this role relative to its level?' Let her name the mismatch before you present your case. When she says cash can't move — she will — ask the scripted question: 'Then how would you want to handle the title and the timing of the cash conversation?' Do not leave without a dated, written cash review with VP sign-off criteria.
Concrete moves:
- Open by closing the March debt in one sentence — no groveling: 'The team-health metrics I promised in March never landed; that's on m…
- Why: The council weighed the scenario, approved evidence, and 9 recalled shared-context item(s). The brief preserves agreement and disagreement rather than flattening them into one generic answer.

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

## Distinct-decision operation matrix

| # | Agent | Decision input | Retrieval | Memory/artifact writes | Tokens |
|---:|---|---|---|---|---|
| 1 | debrief | Debrief the conversation conversation with Dana Whitfield. | 0 citation id(s) | memory_add; artifact_put | 751 |
| 2 | wingman | She says cash cannot move this cycle. What should I ask for instead of conceding? | context_search:52; knowledgebase_search:2 | — | 1413 |
| 3 | opponent | The scope has expanded beyond my level: I own the roadmap, the cross-functional launch, and the team-health operating rhythm. | context_search:60; knowledgebase_search:2 | — | 1346 |
| 4 | coach | Prepare A long-deferred raise: $185k base and the senior title, after two cycles of 'next time. with Dana Whitfield. | context_search:60; knowledgebase_search:3 | artifact_put | 2636 |
| 5 | wingman | She goes quiet after I name $185k. What should my next sentence be? | context_search:51; knowledgebase_search:1 | — | 1234 |
| 6 | wingman | She wants VP sign-off before any cash movement. What exactly should I ask her to put in writing? | context_search:54; knowledgebase_search:1 | — | 1594 |
| 7 | wingman | She asks why this review is different from the March conversation. What should I say? | context_search:52; knowledgebase_search:2 | — | 1335 |
| 8 | wingman | She offers a title change with no date for compensation review. Should I accept it? | context_search:51; knowledgebase_search:1 | — | 1304 |
| 9 | wingman | She says the posted band stops at my current level. How do I reopen leveling without sounding abrasive? | context_search:50; knowledgebase_search:1 | — | 1260 |
| 10 | wingman | She questions whether the team-health operating rhythm is really owned by me. What proof should I offer? | context_search:51; knowledgebase_search:1 | — | 1297 |

Operation-granular traces are present for **10** of these distinct decision(s).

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
