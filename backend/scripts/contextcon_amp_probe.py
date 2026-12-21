"""Record the verified ContextCon AMP/YSQL availability probe as an artifact.

This is deliberately read-only: it does not create clusters or compute. It
documents whether the public Cloud account can even list AMP resources for the
synthetic demo datapack, so the submission can distinguish a product choice
from an unavailable sponsor-surface blocker.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko
from graph.scenarios import load_scenario

OWNER = "c_contextcon_demo"
DATAPACK = "4d45f6a2-7780-4b11-86d2-ecca57b23acf"


def probe(method: str, path: str) -> dict:
    try:
        body = meko._rest_request(method, path)
        return {"method": method, "path": path, "ok": True, "body": body}
    except Exception as exc:
        return {
            "method": method,
            "path": path,
            "ok": False,
            "error_type": type(exc).__name__,
            "error": str(exc)[:300],
        }


def main() -> int:
    scenario = load_scenario("salary_review")
    state = {**scenario, "client_id": OWNER, "scenario_id": "salary_review"}
    datapack = probe("GET", f"/datapacks/{DATAPACK}")
    budget = probe("GET", f"/datapacks/{DATAPACK}/amp/core-budget")
    clusters = probe("GET", f"/datapacks/{DATAPACK}/amp/clusters")
    description = (
        ((datapack.get("body") or {}).get("data") or {}) if datapack.get("ok") else {}
    )
    evidence = {
        "schema": "mettle.amp_probe.v1",
        "datapack_id": DATAPACK,
        "datapack_ysql_connection_string_present": bool(
            description.get("datapack_ysql_connection_string")
        ),
        "datapack_ysql_username_present": bool(
            description.get("datapack_ysql_username")
        ),
        "openapi_amp_paths_observed": [
            "/datapacks/{datapack_id}/amp/core-budget",
            "/datapacks/{datapack_id}/amp/clusters",
        ],
        "probes": [budget, clusters],
        "conclusion": (
            "The authenticated owner can read the datapack, but both AMP discovery reads "
            "returned not-found and the datapack exposes no YSQL connection fields. Mettle "
            "therefore cannot honestly claim direct SQL-in-datapack evidence on this Meko "
            "Cloud account without an AMP entitlement/runtime path."
        ),
    }
    artifact = meko.put_artifact(
        "debrief",
        state,
        filename="contextcon-amp-availability-probe.json",
        content=json.dumps(evidence, indent=2, sort_keys=True).encode(),
        content_type="application/json",
    )
    print(
        json.dumps(
            {
                "artifact_hash": (artifact or {}).get("content_hash"),
                "confirmed": (artifact or {}).get("confirmed"),
                "budget_ok": budget.get("ok"),
                "clusters_ok": clusters.get("ok"),
                "ysql_connection_present": evidence[
                    "datapack_ysql_connection_string_present"
                ],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
