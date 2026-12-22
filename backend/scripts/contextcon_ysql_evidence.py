"""Build real YugabyteDB/YSQL evidence for the ContextCon synthetic trace.

The script reads the production Meko replay, indexes it into a real YSQL
cluster through the owner-gated audit schema, verifies exact evidence hashes,
and writes a small evidence bundle. It never prints or writes the database
credential-bearing connection URL.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context import meko, ysql_audit
from graph.scenarios import load_scenario

COUNTERPART = {
    "name": "Dana Whitfield",
    "organization": "Meridian Labs",
}


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


def _json(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, default=str)


def _safe_endpoint(url: str | None) -> dict[str, object]:
    if not url:
        return {}
    try:
        parsed = urlsplit(url)
    except ValueError:
        return {"url_parseable": False}
    return {
        "scheme": parsed.scheme,
        "host": parsed.hostname,
        "port": parsed.port,
        "database": parsed.path.lstrip("/") or None,
        "credentials_included_in_evidence": False,
    }


def _server_version() -> str | None:
    url = ysql_audit.database_url()
    if not url:
        return None
    try:
        import psycopg

        with psycopg.connect(url, connect_timeout=8) as conn:
            row = conn.execute("SELECT version()").fetchone()
            return str(row[0]) if row else None
    except Exception:
        return None


def _fetch_replay(base_url: str, owner: str) -> dict:
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=90) as client:
        response = client.post(
            "/meko/replay",
            json={
                "scenario_id": "salary_review",
                "counterpart_profile": COUNTERPART,
                "limit": 50,
            },
            headers={"x-mettle-client-id": owner},
        )
        response.raise_for_status()
        data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError("replay endpoint returned a non-object response")
    return data


def _verification_dict(sync: dict) -> dict:
    verification = sync.get("verification")
    if isinstance(verification, str):
        try:
            verification = json.loads(verification)
        except json.JSONDecodeError:
            verification = {"raw": verification}
    return verification if isinstance(verification, dict) else {}


def build_markdown(evidence: dict) -> str:
    sync = evidence["sync"]
    verification = evidence["verification"]
    queries = (evidence.get("evidence") or {}).get("queries") or {}
    lines = [
        "# Mettle YSQL audit evidence",
        "",
        f"Generated: `{evidence['generated_at']}`",
        "",
        "## Boundary",
        "",
        "Meko remains the context and memory system of record. YugabyteDB/YSQL is a structured audit index over the newest distinct decisions in the synthetic ContextCon replay: it stores normalized decision keys, agent/conversation references, bounded operation summaries, token counts, artifact references, and SHA-256 evidence hashes. It does not replace Meko memory, does not mirror exploratory duplicate turns, and is not a second memory write path.",
        "",
        "The export is owner-gated to `c_contextcon_demo`; ordinary Mettle user content is not copied into a central SQL audit database.",
        "",
        "## Engine",
        "",
        f"- Version: `{evidence.get('engine_version') or 'unavailable'}`",
        f"- Endpoint metadata: `{json.dumps(evidence.get('endpoint'), sort_keys=True)}`",
        "- Credentials: not included in this evidence bundle.",
        "",
        "## Sync verification",
        "",
        f"- Sync id: `{sync.get('sync_id')}`",
        f"- Run hash: `{sync.get('run_hash')}`",
        f"- Source replay turns read: **{verification.get('source_replay_turns', 'unknown')}**",
        f"- Canonical distinct decisions indexed: **{verification.get('expected_decisions', 0)}**",
        f"- Missing in YSQL: **{verification.get('missing_in_ysql', 'unknown')}**",
        f"- Evidence-hash mismatches: **{verification.get('mismatched_evidence_hashes', 'unknown')}**",
        f"- Exact hash match: **{verification.get('exact_hash_match', False)}**",
        "",
        "## Fixed SQL evidence queries",
        "",
    ]
    for name, query in queries.items():
        lines.extend(
            [
                f"### {name}",
                "",
                "```sql",
                str(query.get("sql") or ""),
                "```",
                "",
                "Result:",
                "",
                "```json",
                _json(query.get("rows") or []),
                "```",
                "",
            ]
        )
    lines.extend(
        [
            "## Reproduction",
            "",
            "1. Start YugabyteDB 2026.1.3.2 (validated build `b0`) and provide a credential-bearing URL only through `YSQL_AUDIT_DATABASE_URL` or `YUGABYTE_YSQL_URL`.",
            "2. Run `python backend/scripts/contextcon_ysql_evidence.py --base-url https://ungethe--mettle-agent.modal.run`.",
            "3. Compare `ysql-evidence.json` with the live Meko replay and artifact hashes. The JSON export includes the bounded canonical row payloads needed to recompute every evidence hash. The schema is in `schema.sql`; all queries above are fixed and bounded.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="https://ungethe--mettle-agent.modal.run")
    parser.add_argument("--owner", default="c_contextcon_demo")
    parser.add_argument(
        "--output-dir",
        default=str(
            Path(__file__).resolve().parents[2]
            / "docs"
            / "contextcon-demo-episode"
            / "ysql"
        ),
    )
    parser.add_argument(
        "--skip-artifact-upload",
        action="store_true",
        help="Only write local evidence files; do not write hash artifacts to Meko.",
    )
    args = parser.parse_args()

    if not ysql_audit.configured():
        raise SystemExit(
            "Set YSQL_AUDIT_DATABASE_URL or YUGABYTE_YSQL_URL for the throwaway/real YSQL cluster."
        )

    replay = _fetch_replay(args.base_url, args.owner)
    canonical_rows = ysql_audit.canonical_decision_rows(
        ysql_audit.replay_decision_rows(replay, owner_scope=args.owner)
    )
    sync = ysql_audit.sync_replay(replay)
    if sync.get("status") != "ready":
        raise SystemExit(f"YSQL sync failed: {_json(sync)}")
    evidence = ysql_audit.evidence_summary(
        owner_scope=args.owner,
        scenario_id=str(replay.get("scenario_id") or "salary-review"),
        counterpart_key=str(
            replay.get("counterpart_key") or "dana-whitfield--meridianlabs"
        ),
    )
    verification = _verification_dict(sync)
    payload = {
        "schema": "mettle.ysql_evidence.v1",
        "generated_at": _utcnow(),
        "base_url": args.base_url,
        "owner_scope": args.owner,
        "engine_version": _server_version(),
        "endpoint": _safe_endpoint(ysql_audit.database_url()),
        "meko_replay": {
            "status": replay.get("status"),
            "datapack_id": replay.get("datapack_id"),
            "turn_count": replay.get("turn_count"),
            "conversation_count": replay.get("conversation_count"),
            "agents": replay.get("agents"),
        },
        "sync": sync,
        "verification": verification,
        "canonical_decisions": canonical_rows,
        "evidence": evidence,
        "privacy_boundary": {
            "approved_owner_scopes": sorted(ysql_audit.allowed_owner_scopes()),
            "ordinary_user_content_copied": False,
            "credentials_included": False,
        },
    }
    markdown = build_markdown(payload)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ysql-evidence.json").write_text(_json(payload) + "\n")
    (out_dir / "ysql-proof.md").write_text(markdown)
    (out_dir / "schema.sql").write_text(
        ";\n\n".join(statement.strip() for statement in ysql_audit.SCHEMA_STATEMENTS)
        + ";\n"
    )

    uploaded = {}
    if not args.skip_artifact_upload:
        scenario = load_scenario("salary_review")
        state = {**scenario, "client_id": args.owner, "scenario_id": "salary_review"}
        json_artifact = meko.put_artifact(
            "debrief",
            state,
            filename="contextcon-ysql-evidence.json",
            content=(_json(payload) + "\n").encode(),
            content_type="application/json",
        )
        markdown_artifact = meko.put_artifact(
            "debrief",
            state,
            filename="contextcon-ysql-proof.md",
            content=markdown.encode(),
            content_type="text/markdown",
        )
        uploaded = {
            "json_artifact": json_artifact,
            "markdown_artifact": markdown_artifact,
        }
        (out_dir / "artifact-uploads.json").write_text(_json(uploaded) + "\n")

    print(
        _json(
            {
                "output_dir": str(out_dir),
                "sync_status": sync.get("status"),
                "sync_id": sync.get("sync_id"),
                "exact_hash_match": verification.get("exact_hash_match"),
                "decision_count": verification.get("expected_decisions"),
                "artifact_hashes": {
                    key: (value or {}).get("content_hash")
                    for key, value in uploaded.items()
                },
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
