# Memoria bounty — competitive field analysis (2026-12-23, day 1)

> Internal analysis. Companion to `MEMORIA.md`. Sourced from the live
> submission issues on `thervee/memoria` (bounties are submitted as public
> GitHub issues) and the post-mortem library across this workspace.

## The field, ~15 hours after the window opened

31 issues, ~15 submissions across every lane. Three accounts dominate:

| Hunter     | Lanes entered                                                                           | $MEMORIA held | Pattern                                                            |
| ---------- | --------------------------------------------------------------------------------------- | ------------- | ------------------------------------------------------------------ |
| @Radz91    | Framework (CrewAI), Build (Limit Scout), MCP guide (Windsurf), Walkthrough, Bug reports | 446,954       | Five lanes in one day, all with quantitative before/after evidence |
| @creasylol | Demo agent, MCP guide (Muse CLI), Bug reports                                           | 477,702       | Three lanes, stdlib-minimal tooling                                |
| @Guzman0   | Framework (LangGraph — our exact lane+framework), Walkthrough                           | 442,620       | Deep single lane, cross-tool memory story                          |

Plus @Radenlingga (Cline guide), @Ryanmahrez44 (Testing & Docs, detailed
onboarding-blocker report). Every one of them **already held 410k–480k
$MEMORIA when the window opened** — eligibility was pre-positioned before
Dec 23. We still had neither tokens nor an account at that point.

## The two entries in our lane are not low-effort

**Guzman0/memoria-langgraph-bridge** — LangGraph, same as us. Hook: "I saved
a memory in Claude Code. Three hours later, a separate LangGraph app found
that exact memory." Cross-tool memory (Claude Code → LangGraph), reusable
recall/remember nodes, no-LLM-key demo, 29 tests on Windows+Ubuntu CI, two
chain-anchored verified receipts.

**Radz91/crewai-memoria-starter** — CrewAI. Hook: "What a guardrail refuses
today, the next process already knows." Quantified A/B: release notes crew,
drafts 2/refused 1 without memory → **1 draft, 0 refused** with memory, plus
a control arm without Memoria. Different tasks across runs, so it is not a
copy artifact.

**Radz91/memoria-limit-scout** (Build lane) — quantified: session 1
14 requests/7 refused → session 2 **7 requests/0 refused**; re-measures when
the remembered limit is stale or refused; ignores invalidly-signed memories;
`record_outcome` closes the loop; 1:23 demo video.

## Honest comparison — us vs. them

Where we are stronger:

- **Receipt evidence depth**: 18 receipts, all fully chain-verified with
  committed CLI transcripts vs. their 1–2 each.
- **Offline verifier vendored into the repo** plus a two-process pytest —
  the proof chain is reproducible by a judge, not just described.
- Real engineering in the integration layer (single-session actor pattern
  for anyio/MCP — a genuine gotcha documented for other integrators).

Where they are stronger — and these are the gaps that decide judging:

1. **They measure what memory is worth; we only show that memory works.**
   Every strong entry has a quantified before/after: refused requests,
   extra drafts, duplicate model calls. Ours says "recalled 5 memories,
   answer grounded in them" — mechanically correct, economically silent.
   _This is the single biggest fixable gap._
2. **Cross-tool memory story.** Guzman0's Claude Code → LangGraph transfer
   is a more compelling demonstration of _shared_ memory than our
   same-agent-two-sessions loop. We could replicate it cheaply: save in our
   agent, recall in Claude Code (officially supported), or the reverse.
3. **Video.** Limit Scout has a tight 1:23 captioned demo. Ours is
   scripted but unrecorded (blocked on credits).
4. **They were first.** First-valid-submission-wins: if their entries pass
   verification, lane position is decided regardless of our quality.

## Lane-by-lane realistic assessment

| Lane                   | Slots | State                                                             | Our realistic position                                                                                                                  |
| ---------------------- | ----- | ----------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Framework Starter      | 1     | 2 strong complete submissions (Guzman0 LangGraph, Radz91 CrewAI)  | Lost unless both fail verification                                                                                                      |
| Build Lane Demo Agents | 2     | Limit Scout (strong) + creasylol (thinner: stdlib, offline tests) | Second slot possibly open; needs video + quantified demo                                                                                |
| MCP Client Guides      | 2     | 3 submissions (Windsurf, Muse, Cline)                             | Probably full; low differentiation                                                                                                      |
| Bug Reports & Docs     | 2     | 2 submissions, mixed depth                                        | Open if theirs are shallow — we have a real one (anyio cancel-scope/httpx2 confusion, MEMORIA_URL inconsistency is taken by Ryanmahrez) |
| Walkthrough            | 2     | 3 claims                                                          | Crowded, lowest effort floor                                                                                                            |
| Testing & Docs         | 1     | Ryanmahrez44, detailed and genuine                                | Probably taken                                                                                                                          |

## The meta-lesson the post-mortems already taught us — and we re-learned

1. **Centaur said "start day one". The correction: winners start before day
   one.** Every serious competitor had 400k+ $MEMORIA in wallet before the
   window opened. Eligibility, wallet, credits, account setup are pre-window
   work. In first-valid-wins formats the effective deadline is hour 24, not
   the published close.
2. **Mezo said entry selection is half the outcome.** A bounty swept in
   day one by prepared hunters is close to structurally unwinnable for a
   late entrant. The honest EV calculation: our marginal cost to submit is
   small (tokens we may want anyway, one claim transaction, issue text
   mostly written), and verification does invalidate weak entries — so
   submitting is still positive-EV, but the _expected_ outcome is a loss in
   the contested lanes. ContextCon, where we are already published with a
   differentiated evidence surface and a Jan 17 deadline, is the higher-EV
   target for the same work.
3. **Kane/doorknock said: quantified proof from the wild, zero-friction
   judge access.** Winners count things (250/250 amounts, 11/11 mutations)
   and let judges verify without keys. Our no-LLM-key design is right; the
   missing piece is a judge-runnable path that needs no Memoria key at all
   (recorded session replay / offline evidence inspection) and numbers in
   the demo.
4. **Centaur said: one legible question.** Their hooks beat ours: "what a
   guardrail refuses today, the next process already knows" vs our "remember
   what your counterpart committed to". Ours is good but the demo must answer
   "what is that worth?" in numbers.

## Recommendations, in order

1. **Submit anyway once eligibility lands** — marginal cost is small,
   invalidations are common (half-finished entries don't hold slots), and
   the evidence package is genuinely deeper than the field's.
2. **Close the quantified-demo gap before recording the video** — add a
   measurable A/B to the demo: tokens/model calls/duplicate work with vs
   without memory. One day of work, largest quality jump available.
3. **Add the cross-tool arm** — recall our agent's memories from Claude
   Code or vice versa; cheap, and matches the strongest entry's best trick.
4. **Sequence claims for EV, not preference**: assess which lanes are
   still open at the moment eligibility lands (check issue state then —
   verification comments will tell which submissions passed).
5. **Treat ContextCon as the primary target for this work** — the weave-in
   is already staged; the same evidence is rare and differentiated there.
6. **Playbook addition for the next bounty**: pre-position eligibility
   (wallet, token minimums, account, credits) before the window opens;
   treat hour 24 as the real deadline in first-valid-wins formats.
