export const contextconYsqlEvidence = {
  "canonicalDecisions": 12,
  "endpoint": {
    "credentials_included_in_evidence": false,
    "database": "mettle_ysql_validation3",
    "host": "127.0.0.1",
    "port": 5433,
    "scheme": "postgresql"
  },
  "engineVersion": "PostgreSQL 15.12-YB-2026.1.3.2-b0 on x86_64-pc-linux-gnu, compiled by clang version 21.1.1 (https://github.com/yugabyte/llvm-project.git efca861cc42178cc4c555d605b36c79d7d121cc1), 64-bit",
  "exactHashMatch": true,
  "generatedAt": "2026-12-22T02:26:58.504334+00:00",
  "insertedDecisions": 12,
  "jsonArtifactHash": "c5d460d9ecec96cb0182cde5808188f342af563adda91409f643793d17378b51",
  "markdownArtifactHash": "5cddf8f2e99f1b6a5214a08e33b8186e81f32bdcdc99cecf85fbb3b7b3012da6",
  "mekoReplay": {
    "agents": [
      "mettle:coach",
      "mettle:debrief",
      "mettle:opponent",
      "mettle:wingman"
    ],
    "conversation_count": 4,
    "datapack_id": "4d45f6a2-7780-4b11-86d2-ecca57b23acf",
    "status": "ready",
    "turn_count": 32
  },
  "mismatchedEvidenceHashes": 0,
  "missingInYsql": 0,
  "privacyBoundary": {
    "approved_owner_scopes": [
      "c_contextcon_demo"
    ],
    "credentials_included": false,
    "ordinary_user_content_copied": false
  },
  "queries": {
    "artifact_references": {
      "rows": [
        [
          "354080b7c7da6f63fe52d79d228564bb1e8a4ced2c5bc6fa298e64d575f2198b",
          1
        ],
        [
          "5032e55d22bc1081b74d9928d2a943cd9258ba0425daa60d65ec62e7a6a880c3",
          1
        ],
        [
          "8fba4dfd0a7a55644882273f8cb9fb697e79695c0b0854449e2019f7d58f9811",
          1
        ]
      ],
      "sql": "SELECT artifact_hash, COUNT(*)::int AS references FROM mettle_ysql_audit_events WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s AND artifact_hash IS NOT NULL GROUP BY artifact_hash ORDER BY artifact_hash LIMIT 12"
    },
    "checkpoint_stages": {
      "rows": [
        [
          "contextcon-resume-test-b22acb",
          "coach_complete",
          1
        ],
        [
          "contextcon-resume-test-b22acb",
          "wingman_resumed",
          1
        ]
      ],
      "sql": "SELECT workflow_run_id, workflow_stage, COUNT(*)::int AS decisions FROM mettle_ysql_audit_decisions WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s AND workflow_run_id IS NOT NULL GROUP BY workflow_run_id, workflow_stage ORDER BY workflow_run_id, workflow_stage LIMIT 12"
    },
    "decision_hash_index": {
      "rows": [
        [
          "wingman",
          "1b0d1289343831e78e0f9369f19bbd6c",
          "1129b6d2514e9ca3f302368e1077e9134dcaa5a45d523808408e94982381271a",
          null,
          null,
          null,
          3,
          1159,
          "2026-12-21 22:17:50.944+00"
        ],
        [
          "debrief",
          "52d50f9ee794fd72888fae6c1d64a9c3",
          "f96f55e08aad25e99ce28fb8a326fb1961ef0ac0142397b98b88c2a00235dbe6",
          "8fba4dfd0a7a55644882273f8cb9fb697e79695c0b0854449e2019f7d58f9811",
          null,
          null,
          3,
          751,
          "2026-12-21 20:20:36.961+00"
        ],
        [
          "opponent",
          "1d8c00609c5bded47e8b219e8fefa195",
          "f3b3a346315f1d65fc6d83e21407a82abd9f9805ceb83668a202b1e5b0f46c23",
          null,
          null,
          null,
          3,
          1346,
          "2026-12-21 20:20:29.585+00"
        ],
        [
          "coach",
          "160ac010c4071cfeb933cb5fb04b89ad",
          "ce7f03c7167d5315defa040e8a30af8490c4607802e4dd6207835d777bc82c7d",
          "354080b7c7da6f63fe52d79d228564bb1e8a4ced2c5bc6fa298e64d575f2198b",
          null,
          null,
          4,
          2636,
          "2026-12-21 20:20:24.271+00"
        ],
        [
          "wingman",
          "45bc9c146df236b8e498393c60f61ee3",
          "327f1e11ab2d2a4dbea77357ca6d7516dc512a9976f6f144a0b5a76a06edb3f6",
          null,
          null,
          null,
          3,
          1234,
          "2026-12-21 20:19:11.563+00"
        ],
        [
          "wingman",
          "c189a35577f054976f979eb00b4f803d",
          "734bc342fc8195e03a2a0d04da4f81556c0526fdebf2576a88805af744582e44",
          null,
          null,
          null,
          3,
          1594,
          "2026-12-21 20:19:07.59+00"
        ],
        [
          "wingman",
          "66331a1f58bd5c02545bf3a8754262f6",
          "6c6ca6d41eb9efd891286b460f55bfd0953f0f53db863e3c82642f464f0f9e20",
          null,
          null,
          null,
          3,
          1335,
          "2026-12-21 20:19:03.44+00"
        ],
        [
          "wingman",
          "dc5988b5d67a0c3cda7ee0a93d8cb1fd",
          "e1123ae369e99ee2344783a0cdce182a58bc0f345c4a2e120099a1ef138a1bcf",
          null,
          null,
          null,
          3,
          1304,
          "2026-12-21 20:18:59.349+00"
        ],
        [
          "wingman",
          "87ecd84496bbc09584b89069bcc7c36e",
          "e9b85d0b7c325882c67e67f9fd8bf42eb4f4def9fb08a653d2dce724345a2414",
          null,
          null,
          null,
          3,
          1260,
          "2026-12-21 20:18:55.579+00"
        ],
        [
          "wingman",
          "baa14340bf0a214b8c775d966e7f10e4",
          "fa11892e0bd48a00ab7bc0e9469fcf78bf2380f775f3f5f26429d43af798c8df",
          null,
          null,
          null,
          3,
          1297,
          "2026-12-21 20:18:51.696+00"
        ],
        [
          "wingman",
          "85c6ac9637232c55069a12d14777d8ec",
          "b740edea0d5f9807deee9606929d0486a82b56ec1efd2c5eabd78573f57cc32c",
          null,
          "contextcon-resume-test-b22acb",
          "wingman_resumed",
          2,
          0,
          "2026-12-21 20:13:13.175+00"
        ],
        [
          "coach",
          "17e939f410f799b611d7716f1ab1f773",
          "981796dd74ad298e32a090e607df52b779f42a5dd57c05d0f261ec43054ee335",
          "5032e55d22bc1081b74d9928d2a943cd9258ba0425daa60d65ec62e7a6a880c3",
          "contextcon-resume-test-b22acb",
          "coach_complete",
          3,
          0,
          "2026-12-21 20:11:26.446+00"
        ]
      ],
      "sql": "SELECT agent, message_id, evidence_hash, artifact_hash, workflow_run_id, workflow_stage, operation_count, (input_tokens + output_tokens)::int AS total_tokens, traced_at::text FROM mettle_ysql_audit_decisions WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s ORDER BY traced_at DESC, agent LIMIT 15"
    },
    "decisions_by_agent": {
      "rows": [
        [
          "coach",
          2,
          2636,
          2
        ],
        [
          "debrief",
          1,
          751,
          1
        ],
        [
          "opponent",
          1,
          1346,
          1
        ],
        [
          "wingman",
          8,
          9183,
          8
        ]
      ],
      "sql": "SELECT agent, COUNT(*)::int AS decisions, COALESCE(SUM(input_tokens + output_tokens), 0)::int AS tokens, COUNT(*) FILTER (WHERE operation_count > 0)::int AS operation_traced FROM mettle_ysql_audit_decisions WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s GROUP BY agent ORDER BY agent"
    },
    "latest_sync": {
      "rows": [
        [
          "0821e7e47c24f6672d2ca4fe476d8631",
          32,
          12,
          0,
          "cf86ead416691fed2d361d04f41b4ada7f44b14b1da321fbe35966085024e85b",
          "2026-12-22 02:26:57.557633+00"
        ]
      ],
      "sql": "SELECT sync_id, replay_turn_count, inserted_decision_count, existing_decision_count, run_hash, created_at::text FROM mettle_ysql_sync_runs WHERE owner_scope = %s AND scenario_id = %s AND counterpart_key = %s ORDER BY created_at DESC LIMIT 1"
    }
  },
  "runHash": "cf86ead416691fed2d361d04f41b4ada7f44b14b1da321fbe35966085024e85b",
  "schema": "mettle.ysql_evidence.v1",
  "sourceReplayTurns": 32,
  "syncId": "0821e7e47c24f6672d2ca4fe476d8631"
} as const;
