"""Seed the clean synthetic ContextCon demo datapack.

The fixture is intentionally small but realistic: exact Dana commitments and
lessons, unrelated counterpart noise, and the two knowledge documents used by
the live judge demo. It creates a fresh datapack unless --datapack-id is given.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko  # noqa: E402
from context.meko import MekoClient  # noqa: E402
from scripts.benchmark_meko_tokens import (  # noqa: E402
    build_corpus,
    create_datapack,
    seed_datapack,
)
from scripts.meko_selflearning_fix_wingman import LESSON, TACTIC  # noqa: E402
from scripts.seed_meko_knowledge import upload_file, wait_for_index  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def demo_state(owner: str) -> dict:
    return {
        "client_id": owner,
        "scenario_id": "salary_review",
        "stakes": "A long-deferred raise: $185k base and the senior title",
        "counterpart_profile": {
            "name": "Dana Whitfield",
            "organization": "Meridian Labs",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", default="c_contextcon_demo")
    parser.add_argument("--datapack-id", default="")
    parser.add_argument("--name-prefix", default="mettle-contextcon-demo")
    args = parser.parse_args()

    datapack_id = args.datapack_id or create_datapack(args.name_prefix)
    corpus = build_corpus(scale=1)
    base_seed = seed_datapack(
        datapack_id,
        corpus,
        args.owner,
        seed_conversations=False,
    )

    os.environ["MEKO_DATAPACK_ID"] = datapack_id
    state = demo_state(args.owner)
    supplemental = meko.remember_facts(
        "debrief",
        state,
        [
            {
                "text": LESSON,
                "kind": "debrief_lesson",
                "metadata": {"contextcon_demo": True, "verified": False},
            },
            {
                "text": TACTIC,
                "kind": "debrief_lesson",
                "metadata": {"contextcon_demo": True, "verified": False},
            },
        ],
        dedupe=True,
    )

    documents = []
    with MekoClient() as client:
        conversation_id = meko.ensure_conversation(client, state, "coach", datapack_id)
        for name in ("negotiation-playbook.md", "live-tactics.md"):
            uploaded = upload_file(
                client,
                datapack_id,
                conversation_id,
                ROOT / "knowledge" / name,
            )
            documents.append(
                wait_for_index(client, datapack_id, conversation_id, uploaded)
            )

    print(
        json.dumps(
            {
                "datapack_id": datapack_id,
                "owner": args.owner,
                "base_seed": base_seed,
                "supplemental_memory_rows": supplemental,
                "documents": documents,
            },
            indent=2,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
