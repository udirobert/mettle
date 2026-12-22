import hashlib
import json
import sys
from pathlib import Path

CORE_KEYS = [
    "schema",
    "owner_scope",
    "scenario_id",
    "counterpart_key",
    "agent",
    "agent_id",
    "conversation_id",
    "message_id",
    "input",
    "output",
    "reasoning",
    "citation_ids",
    "memory_ids",
    "artifact_refs",
    "operation_summary",
    "workflow_run_id",
    "workflow_stage",
    "input_tokens",
    "output_tokens",
    "traced_at",
    "meko_datapack_id",
]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def main() -> int:
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("ysql-evidence.json")
    )
    payload = json.loads(path.read_text())
    rows = payload.get("canonical_decisions") or []
    mismatches = []
    for row in rows:
        core = {key: row.get(key) for key in CORE_KEYS}
        recomputed = hashlib.sha256(canonical(core).encode()).hexdigest()
        if recomputed != row.get("evidence_hash"):
            mismatches.append(
                {
                    "agent": row.get("agent"),
                    "message_id": row.get("message_id"),
                    "expected": row.get("evidence_hash"),
                    "recomputed": recomputed,
                }
            )
    print(
        json.dumps(
            {
                "decisions_checked": len(rows),
                "mismatches": len(mismatches),
                "exact_hash_recomputation": not mismatches,
                "mismatch_examples": mismatches[:3],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
