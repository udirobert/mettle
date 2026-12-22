# Mettle Remembered — demo video script

Target runtime: approximately 2 minutes 13 seconds. Theme: **Show Your Work**.

## Scene 1 — title/problem (about 14s)

Mettle Remembered is a five-agent counsel system for high-stakes conversations. The problem is simple: preparation, rehearsal, live help, and debrief all need the same history, but most agents start from zero.

Visual: title card and capability pills, including memory causality, human approval, and YSQL audit evidence.

## Scene 2 — shared memory architecture (about 18s)

Mettle's Scout, Coach, Opponent, Wingman, and Debrief read and write one owner-scoped Meko datapack. Memory carries commitments and preferences. Knowledge carries playbooks. Conversations carry every decision trace, including retrieval, writes, workflow state, and tokens.

Visual: Scout → Coach → Opponent → Wingman → Debrief flowing into one Meko datapack, with read/write cards.

## Scene 3 — live evidence surface (about 35s)

Here is the live judge page after a real Wingman decision. First, the same fixed question is compared with memory on and memory off. The memory-on arm uses shared context; the memory-off arm is ephemeral and performs no retrieval or writeback. Pending lessons remain private until a person approves promotion, and the audit control writes a hash-addressed report covering twelve distinct decisions. Replay then reconstructs input, reasoning, output, citations, retrieval and write operations, token use, and checkpoint stages across Coach, Opponent, Wingman, and Debrief.

Visual: `contextcon-live-demo.mp4` played at 0.92×. The curated recording moves through the completed memory comparison, human-review queue, generated audit artifact, operation-granular replay, token use, resumed checkpoint stages, and the SQL decision-hash index without waiting through rate-limited generation spinner time.

## Scene 4 — verified artifact (about 12s)

The evidence does not stop at text. Coach and Debrief write hash-addressed artifacts. This readback verifies the SHA-256 bytes locally before showing the artifact.

Visual: refreshed `artifact-verified.png`, slow push-in.

## Scene 5 — measurement (about 22s)

We measured the claim rather than asserting it. Across ten baseline runs and ten Meko runs on the same frozen inputs, total tokens fell four point two nine times, input tokens five point four nine times, and cost three point zero nine times, while deterministic quality slightly improved. Wall-clock overhead is disclosed rather than hidden.

Visual: animated metric cards and the benchmark table.

## Scene 6 — evidence hardening (about 23s)

The hardening is causal, governed, resumable, and SQL-visible. Twelve decisions carry operation-level traces. A separate YugabyteDB engine indexed the same twelve canonical decisions with zero missing rows and zero evidence-hash mismatches. Checkpoint resume and human-approved promotion are visible, while AMP inside the datapack remains a documented boundary rather than a claim.

Visual: four hardening cards for traced decisions, memory causality, human-approved collective memory, and checkpoint continuity, plus a boundary strip showing the exact YSQL validation result and retrieval-remediation score.

## Scene 7 — close (about 11s)

Mettle Remembered is live now. Open the ContextCon evidence page, run one decision, compare memory on and off, inspect the SQL hash index, and verify the audit trail yourself.

Visual: closing URL card and disclosure.
