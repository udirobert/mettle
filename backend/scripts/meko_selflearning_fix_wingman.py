"""Close and verify the Wingman cash-constraint coverage gap in Meko.

This is an operational evidence script for the synthetic ContextCon demo
datapack. It is idempotent where Meko's APIs allow it: exact memory rows are
deduped by Mettle metadata/text and document uploads are content-hash deduped
by Meko.

Usage:
    uv run python scripts/meko_selflearning_fix_wingman.py \
      --datapack-id 95fd0e1a-5666-422b-ad04-7357ce40d0c7 \
      --test-prompt-id 713529f9-66d4-4f4d-a3f9-cdae9952c1d0
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko  # noqa: E402
from context.meko import MekoClient  # noqa: E402
from scripts.seed_meko_knowledge import upload_file, wait_for_index  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

LESSON = (
    "Debrief lesson in a prior rehearsal with Dana Whitfield: when cash cannot move this cycle, "
    "Dana can move the senior title faster than cash; do not accept the title without a dated "
    "cash review that names the VP sign-off criteria before the compensation cycle closes."
)

TACTIC = (
    "Wingman lesson for Dana Whitfield: if she says cash cannot move this cycle, ask instead of conceding: "
    "'Can we confirm the senior title now and put a dated cash review with VP sign-off criteria in "
    "writing before the compensation cycle closes?' Do not trade the title away without that dated cash path."
)


def demo_state(owner: str) -> dict[str, Any]:
    return {
        "client_id": owner,
        "scenario_id": "salary_review",
        "stakes": "A long-deferred raise: $185k base and the senior title",
        "counterpart_profile": {
            "name": "Dana Whitfield",
            "organization": "Meridian Labs",
        },
    }


def upload_documents(
    client: MekoClient, datapack: str, conversation_id: str
) -> list[dict]:
    rows = []
    for name in ("negotiation-playbook.md", "live-tactics.md"):
        uploaded = upload_file(
            client, datapack, conversation_id, ROOT / "knowledge" / name
        )
        rows.append(wait_for_index(client, datapack, conversation_id, uploaded))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--datapack-id", required=True)
    parser.add_argument("--owner", default="c_contextcon_demo")
    parser.add_argument("--log-id", default="")
    parser.add_argument("--test-prompt-id", default="")
    args = parser.parse_args()

    os.environ["MEKO_DATAPACK_ID"] = args.datapack_id
    state = demo_state(args.owner)
    facts = [
        {
            "text": text,
            "kind": "debrief_lesson",
            "metadata": {"selflearning_fix": True, "verified": False},
        }
        for text in (LESSON, TACTIC)
    ]
    memory_rows = meko.remember_facts("debrief", state, facts, dedupe=True)

    with MekoClient() as client:
        conversation_id = meko.ensure_conversation(
            client, state, "wingman", args.datapack_id
        )
        documents = upload_documents(client, args.datapack_id, conversation_id)
        verify_args: dict[str, Any] = {
            "datapack_id": args.datapack_id,
            "conversation_id": conversation_id,
        }
        if args.test_prompt_id:
            verify_args["test_prompt_id"] = args.test_prompt_id
        elif args.log_id:
            verify_args["log_id"] = args.log_id
        else:
            rows = (
                client.call(
                    "selflearning_query_log",
                    {
                        **verify_args,
                        "band": "low,mid",
                        "last": "30d",
                    },
                ).get("rows")
                or []
            )
            match = next(
                (
                    row
                    for row in rows
                    if "cash cannot move" in str(row.get("query", "")).lower()
                ),
                None,
            )
            if not match:
                raise RuntimeError(
                    "no low/mid cash-constraint self-learning search found"
                )
            verify_args["log_id"] = match["id"]
        verification = client.call("selflearning_verify", verify_args)

    print(
        json.dumps(
            {
                "datapack_id": args.datapack_id,
                "memory_rows": memory_rows,
                "documents": documents,
                "verification": verification,
            },
            indent=2,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
