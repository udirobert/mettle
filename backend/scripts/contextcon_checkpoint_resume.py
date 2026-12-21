"""Demonstrate Meko-backed checkpoint/resume across separate OS processes.

`start` runs Coach, writes a hash-addressed workflow checkpoint into the shared
synthetic datapack, and exits before any live-agent work. `resume` is intended
to be run as a second process: it reads the checkpoint back through Meko,
verifies the artifact hash, and continues with Wingman without rerunning Coach.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko
from graph.coach import run_coach
from graph.scenarios import load_scenario
from graph.wingman_reactive import answer_reactive_query

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

OWNER = "c_contextcon_demo"
QUERY = (
    "She says cash cannot move this cycle. What should I ask for instead of conceding?"
)


def base_state(run_id: str, stage: str) -> dict:
    scenario = load_scenario("salary_review")
    return {
        **scenario,
        "client_id": OWNER,
        "scenario_id": "salary_review",
        "workflow_run_id": run_id,
        "workflow_stage": stage,
    }


def start(run_id: str) -> dict:
    state = base_state(run_id, "coach_complete")
    coach_update = run_coach(state)
    resumed_state = {
        key: value
        for key, value in {**state, **coach_update}.items()
        if key
        in {
            "client_id",
            "scenario_id",
            "stakes",
            "counterpart_profile",
            "user_weak_points",
            "coach_analysis",
            "phase",
        }
    }
    checkpoint = meko.write_workflow_checkpoint(
        "coach",
        {**state, **coach_update},
        run_id=run_id,
        stage="coach_complete",
        payload={
            "interrupted_before": "wingman",
            "state": resumed_state,
            "resume_instructions": "Continue with the fixed synthetic Wingman question; do not rerun Coach.",
        },
    )
    return {
        "run_id": run_id,
        "stage": "coach_complete",
        "artifact_hash": ((checkpoint or {}).get("artifact") or {}).get("content_hash"),
        "memory_id": ((checkpoint or {}).get("memory") or {}).get("id"),
        "coach_stage": coach_update.get("coach_stage"),
    }


def resume(run_id: str) -> dict:
    state = base_state(run_id, "wingman_resumed")
    checkpoint = meko.latest_workflow_checkpoint(state, run_id)
    if not checkpoint or not checkpoint.get("artifact_verified"):
        return {
            "run_id": run_id,
            "resumed": False,
            "reason": "checkpoint missing or unverified",
        }
    payload = (checkpoint.get("checkpoint") or {}).get("payload") or {}
    restored = dict(payload.get("state") or {})
    live_state = {
        **state,
        **restored,
        "workflow_run_id": run_id,
        "workflow_stage": "wingman_resumed",
        "transcript": [
            {
                "speaker": "counterpart",
                "text": "I hear the ask, but cash cannot move this cycle.",
                "timestamp": "2026-12-21T15:03:00Z",
            }
        ],
        "open_reactive_query": QUERY,
        "phase": "live",
    }
    wingman = answer_reactive_query(live_state)
    completion = meko.write_workflow_checkpoint(
        "wingman",
        {**live_state, **wingman},
        run_id=run_id,
        stage="wingman_resumed",
        payload={
            "parent_checkpoint": checkpoint.get("artifact_hash"),
            "reply": wingman.get("reactive_reply"),
            "state": {
                "scenario_id": live_state.get("scenario_id"),
                "counterpart_profile": live_state.get("counterpart_profile"),
                "coach_analysis": live_state.get("coach_analysis"),
            },
        },
    )
    return {
        "run_id": run_id,
        "resumed": True,
        "resumed_from_stage": checkpoint.get("stage"),
        "parent_artifact_verified": checkpoint.get("artifact_verified"),
        "reply": wingman.get("reactive_reply"),
        "completion_artifact_hash": ((completion or {}).get("artifact") or {}).get(
            "content_hash"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["start", "resume"])
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()
    run_id = args.run_id or f"contextcon-resume-{uuid.uuid4().hex[:10]}"
    result = start(run_id) if args.mode == "start" else resume(run_id)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
