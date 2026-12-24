# ContextCon weave-in draft — Memoria signed-memory receipts

> **Status: staged draft — NOT in the published submission.** Merge gate per
> `docs/MEMORIA.md`: only after the Memoria bounty entry is submitted, the
> evidence below is reproducible end-to-end, and before Jan 17 2027. If any
> of those slip, the ContextCon entry stays exactly as published.
>
> This document is the ready-to-paste evidence section plus the honesty
> framing review. It must not be referenced from the published submission
> until the gate passes.

## What this adds, in one sentence

The debrief memory content of the synthetic Dana scenario — the same
commitments Mettle's memory layer produces — is additionally written to
Memoria, a third-party signed memory service, yielding **cryptographic
receipts that any judge can verify offline without trusting Mettle, Meko,
or Memoria**: Ed25519 content signatures, EIP-712 wallet signatures, and a
Merkle proof anchored hourly on Robinhood Chain.

## Honesty framing — read before merging

The submission's evidence discipline is its strongest asset; this section
must not weaken it. Three things are true and must be said plainly:

1. **These receipts are not receipts of the ContextCon benchmark pipeline.**
   They attest parallel signed memory writes of the _same synthetic
   extraction content_ (the six Dana commitments/assumptions/notes), made
   through the standalone `mettle-memoria` integration — not writes
   performed by the Meko datapack pipeline during the canonical episode.
   The right claim is "Mettle memory content is externally attestable, here
   is the proof", not "the benchmark's memory writes are chain-anchored".
2. **Memoria is a memory service like Meko is.** It is used here strictly as
   an _attestation/verification layer_. Meko remains the shared context
   layer for all five agents; nothing in the retrieval, writeback, or
   promotion paths changes. One sentence in the submission must say this so
   no judge reads it as memory-layer substitution.
3. **Privacy posture is unchanged**: only the synthetic Dana fixture content
   was written to the third-party service. No real user content ever leaves
   Mettle's own infrastructure.

## Evidence inventory (already committed)

Repo: https://github.com/thisyearnofear/mettle-memoria (MIT)

- 18 memory receipts under `evidence/receipts/`, every one passing all
  offline checks: content SHA-256, Ed25519 signature
  (`signed for persidian/main`), Merkle leaf + proof to batch 7 root
  `0xc35f33ed1ca89162d92ae33a12e1300aa8f01e646855563ef7c4c10068a2c889`,
  chain anchor transaction `0x613d68e954954cf5ff5e7f8e5aadfed616788a8aaf2a7f000ddd69f7ff382243`
  to contract `0x5448de534d32f4db91cbada42b6971290e9298aa` on Robinhood Chain.
- Verbatim `memoria-agent receipt verify` transcripts per receipt under
  `evidence/transcripts/`.
- Two-process memory round-trip: session 1 saves six signed memories and
  exits; a fresh session 2 process recalls them (all `verification:
verified`) and grounds its answer in them. Passing pytest transcript
  committed.

## Draft submission-text addition

Proposed insertion into the HackerEarth submission as a new bullet under
"Post-publication competitive-risk evidence", after the YSQL audit bullet:

> - **Externally signed memory receipts (third-party, chain-anchored):** the
>   six debrief memory items of the synthetic Dana scenario — the same
>   commitment/assumption/constraint content Mettle's memory layer extracts —
>   were written to Memoria, an independent signed-memory service, through the
>   MIT-licensed `mettle-memoria` LangGraph integration. Each write carries a
>   receipt any judge can verify **offline, without trusting Mettle, Meko, or
>   Memoria**: SHA-256 of the signed content, Memoria's Ed25519 signature, the
>   EIP-712 wallet signature, the Merkle proof to the hourly batch root, and
>   the `Anchored` transaction posting that root on Robinhood Chain (batch 7,
>   anchor contract `0x5448de…9298aa`). All 18 receipts pass every check with
>   the official `memoria-agent receipt verify` CLI; verbatim transcripts are
>   committed in the repository. This is an attestation layer on top of — not
>   a replacement for — the Meko shared context layer: retrieval, writeback,
>   and promotion semantics are unchanged. Only synthetic fixture content was
>   written to the third-party service. It demonstrates that Mettle's memory
>   content is externally attestable end-to-end, complementing the relational
>   YSQL audit index with portable cryptographic proof.

And one line in "Privacy and evidence posture":

> - Signed-memory receipts cover synthetic fixture content only; no real user
>   content is written to any third-party memory service.

## Optional stronger variant — live sidecar in product code

The receipts above are parallel writes. A stronger version wires
`record_debrief` (backend/context/memory.py) to emit a Memoria receipt at
the moment a real debrief-memory write happens, env-flagged
(`MEMORIA_RECEIPTS=1`), additive-only: no change to what is stored in Meko
or Postgres, receipt id returned alongside the existing counterpart ref.

**Recommendation: do not build this before ContextCon judging.** Reasons:
it touches the exact surface the canonical episode evidence was generated
against; the parallel-write version already makes the point; and judging
closes Jan 24 — four weeks away. Post-judging, it is a legitimate product
feature independent of any contest.

## Checklist before merging into the submission

- [ ] Memoria bounty entry submitted (per plan ordering)
- [ ] Re-run `memoria-agent receipt verify` on two sample receipts and paste
      fresh output into this document
- [ ] Confirm the mettle-memoria repo is public and CI-clean clone-and-run
- [ ] Update the HackerEarth submission text (one bullet + one privacy line)
- [ ] Regenerate nothing else — no changes to canonical evidence, replay, or
      benchmark artifacts
