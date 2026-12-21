"""Upload Mettle's negotiation playbook into a Meko datapack knowledge base.

Usage:
    uv run python scripts/seed_meko_knowledge.py --owner demo

Pass --datapack-id for the synthetic public demo datapack. The script prints
only document keys/statuses, never presigned upload URLs.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context.meko import MekoClient, _agent_id, _datapack, ensure_conversation  # noqa: E402

PLAYBOOK = Path(__file__).resolve().parents[1] / "knowledge" / "negotiation-playbook.md"


def _nested(result: dict, *names: str):
    for name in names:
        value = result.get(name)
        if value:
            return value
    upload = result.get("upload")
    if isinstance(upload, dict):
        for name in names:
            value = upload.get(name)
            if value:
                return value
    return None


def upload_file(
    client: MekoClient, datapack: str, conversation_id: str, path: Path
) -> dict:
    content = path.read_bytes()
    result = client.call(
        "knowledgebase_upload_document",
        {
            "filename": path.name,
            "size": len(content),
            "content_hash": hashlib.sha256(content).hexdigest(),
            "content_head_base64": base64.b64encode(content[:3072]).decode(),
            "conversation_id": conversation_id,
            "agent_id": _agent_id("coach"),
            "datapack_id": datapack,
        },
    )
    if not isinstance(result, dict):
        raise RuntimeError(f"unexpected upload response: {type(result).__name__}")
    if result.get("already_uploaded") or result.get("status") in {
        "indexed",
        "complete",
        "ready",
    }:
        return result

    url = _nested(result, "upload_url", "url", "presigned_url")
    fields = _nested(result, "fields", "upload_fields", "form_fields") or {}
    if not url:
        # Some Meko versions deduplicate by hash and return only the document key.
        if result.get("key") or result.get("document_key"):
            return result
        raise RuntimeError(
            f"upload response had no URL or document key: {sorted(result)}"
        )

    upload = httpx.post(
        url,
        data=fields,
        files={"file": (path.name, content, "text/markdown")},
        timeout=30,
    )
    if upload.status_code >= 400:
        raise RuntimeError(f"S3 upload failed with status {upload.status_code}")
    return result


def wait_for_index(
    client: MekoClient, datapack: str, conversation_id: str, result: dict
) -> dict:
    key = (
        result.get("key")
        or result.get("document_key")
        or _nested(result, "key", "document_key")
    )
    if not key:
        return {"status": "uploaded_unpolled", "raw_keys": sorted(result)}
    for _ in range(30):
        status = client.call(
            "knowledgebase_document_status",
            {
                "document_key": key,
                "conversation_id": conversation_id,
                "agent_id": _agent_id("coach"),
                "datapack_id": datapack,
            },
        )
        state = str(
            (status or {}).get("status")
            or (status or {}).get("indexing_status")
            or (status or {}).get("state")
            or ""
        ).lower()
        if state in {"indexed", "complete", "completed", "ready", "done"}:
            return {"key": key, **(status if isinstance(status, dict) else {})}
        if state in {"failed", "error"}:
            raise RuntimeError(f"knowledge indexing failed: {status}")
        time.sleep(1)
    return {"key": key, "status": "still_indexing"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", default="demo")
    parser.add_argument("--datapack-id", default="")
    args = parser.parse_args()

    state = {
        "client_id": args.owner,
        "scenario_id": "knowledge_seed",
        "counterpart_profile": {"name": "Mettle", "organization": "Mettle"},
    }
    with MekoClient() as client:
        datapack = args.datapack_id or _datapack(client, args.owner)
        conversation_id = ensure_conversation(client, state, "coach", datapack)
        uploaded = upload_file(client, datapack, conversation_id, PLAYBOOK)
        final = wait_for_index(client, datapack, conversation_id, uploaded)

    print({"datapack_id": datapack, "document": final})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
