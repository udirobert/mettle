# Mettle Remembered — demo video script

Target runtime: approximately 2 minutes 10 seconds. Theme: **Show Your Work**.

## Scene 1 — title/problem (about 13s)

Mettle Remembered is a five-agent counsel system for high-stakes conversations. The problem is simple: preparation, rehearsal, live help, and debrief all need the same history, but most agents start from zero.

Visual: title card, then the five-agent lifecycle.

## Scene 2 — shared memory architecture (about 15s)

Mettle's Scout, Coach, Opponent, Wingman, and Debrief read and write one owner-scoped Meko datapack. Memory carries commitments and preferences. Knowledge carries playbooks. Conversations carry every decision trace.

Visual: Scout → Coach → Opponent → Wingman → Debrief flowing into one Meko datapack.

## Scene 3 — live decision and replay (about 44s)

Here is the live judge page. The fixed synthetic scenario is Dana Whitfield, a manager who has deferred a raise twice. When the Wingman is told that cash cannot move this cycle, it does not improvise generic advice. It recalls that title can move faster than cash, that above-band cash needs VP sign-off, and that the user must preserve a dated written cash path. The answer is stored as another real Wingman turn. The replay then reconstructs input, reasoning, output, citations, and artifact hashes across Coach, Opponent, Wingman, and Debrief.

Visual: `contextcon-live-demo.mp4`, beginning with the click and continuing through the replayed turns.

## Scene 4 — verified artifact (about 11s)

The evidence does not stop at text. Coach and Debrief write hash-addressed artifacts. This readback verifies the SHA-256 bytes locally before showing the artifact.

Visual: `artifact-verified.png`, slow push-in.

## Scene 5 — measurement (about 19s)

We measured the claim rather than asserting it. Across ten baseline runs and ten Meko runs on the same frozen inputs, total tokens fell four point two nine times, input tokens five point four nine times, and cost three point zero nine times, while deterministic quality slightly improved. Wall-clock overhead is disclosed rather than hidden.

Visual: animated metric cards and the benchmark table.

## Scene 6 — self-learning and privacy (about 18s)

Meko's self-learning loop also shaped the build. A weak Wingman search improved from zero point three seven to zero point six seven five eight after targeted memory and knowledge remediation. The demo uses synthetic data, and ordinary users remain isolated in per-owner datapacks.

Visual: self-learning score card plus trust-boundary cards.

## Scene 7 — close (about 11s)

Mettle Remembered is live now. Open the ContextCon evidence page, run one decision, replay why it happened, and verify the artifact yourself.

Visual: closing URL card.
