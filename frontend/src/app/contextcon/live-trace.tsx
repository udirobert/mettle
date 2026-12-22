'use client';

import { useState } from 'react';

import { contextconYsqlEvidence } from '@/lib/contextcon-ysql-evidence';

type DecisionResponse = {
  reply?: string;
  degraded?: boolean;
  reason?: string;
};

type TraceOperation = {
  tool?: string;
  kind?: string;
  status?: string;
  detail?: string;
  query?: string;
  result_count?: number;
  selected_count?: number;
  input_tokens?: number;
  output_tokens?: number;
  artifact_hash?: string;
};

type DecisionTrace = {
  schema?: string;
  retrieval?: {
    status?: string;
    query?: string;
    counts?: Record<string, number>;
    token_savings?: { tokens_saved?: number } | null;
    citations?: Array<{ kind?: string; id?: string; text?: string }>;
  };
  operations?: TraceOperation[];
};

type ReplayTurn = {
  ts?: string;
  agent?: string;
  conversation_id?: string;
  input?: string;
  reasoning?: string;
  output?: string;
  citation_ids?: string[];
  artifact_hash?: string;
  workflow_run_id?: string;
  workflow_stage?: string;
  decision_trace?: DecisionTrace | null;
};

type ReplayResponse = {
  status?: string;
  turn_count?: number;
  conversation_count?: number;
  agents?: string[];
  turns?: ReplayTurn[];
  degraded?: boolean;
  reason?: string;
};

type ArtifactResponse = {
  found?: boolean;
  degraded?: boolean;
  reason?: string;
  artifact?: {
    filename?: string;
    content_type?: string;
    size_bytes?: number;
    verified?: boolean;
    text?: string;
  };
};

type LearningsResponse = {
  status?: string;
  reason?: string;
  learnings?: Array<{
    id?: string;
    text?: string;
    agent_id?: string;
    created_at?: string;
  }>;
};

type PromotionResponse = {
  promoted?: boolean;
  reason?: string;
  memory_id?: string;
  review_artifact?: {
    content_hash?: string;
    confirmed?: boolean;
  };
};

type AblationResponse = {
  status?: string;
  reason?: string;
  memory_on?: {
    reply?: string;
    recall_status?: string;
    memory_count?: number;
    knowledge_count?: number;
    prior_turn_count?: number;
  };
  memory_off?: {
    reply?: string;
    recall_status?: string;
    recall_reason?: string;
  };
  artifact?: {
    content_hash?: string;
    confirmed?: boolean;
  };
};

type AuditResponse = {
  generated?: boolean;
  reason?: string;
  artifact?: {
    content_hash?: string;
    confirmed?: boolean;
  };
  messages?: number;
  llm_calls?: number;
  memory_count?: number;
  replay_turns?: number;
  distinct_decisions?: number;
};

const buttonStyle = {
  border: '1px solid #2d2a24',
  borderRadius: 999,
  background: '#2d2a24',
  color: '#fffaf0',
  cursor: 'pointer',
  fontWeight: 700,
  padding: '0.72rem 1rem',
} as const;

const secondaryButtonStyle = {
  ...buttonStyle,
  background: '#fffaf0',
  color: '#2d2a24',
} as const;

const cardStyle = {
  background: '#fffdf7',
  border: '1px solid #e2dccb',
  borderRadius: 18,
  padding: '1rem',
} as const;

async function postJson<T>(url: string, body: unknown = {}): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
  return (await response.json()) as T;
}

function replayTimestampKey(value?: string): string {
  const match = value?.match(/(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?/);
  if (!match) return '';
  const milliseconds = `${match[3] || ''}000`.slice(0, 3);
  return `${match[1]}T${match[2]}.${milliseconds}`;
}

const canonicalTraceTimestamps = new Set(
  contextconYsqlEvidence.queries.decision_hash_index.rows
    .map((row) => replayTimestampKey(row[8]))
    .filter(Boolean),
);

function replayDecisionKey(turn: ReplayTurn): string {
  return [turn.agent || '', turn.input || '', turn.workflow_run_id || ''].join('\u001f');
}

function canonicalReplayTurns(turns: ReplayTurn[], limit = 12): ReplayTurn[] {
  const selected: ReplayTurn[] = [];
  const seen = new Set<string>();
  for (let index = turns.length - 1; index >= 0; index -= 1) {
    const turn = turns[index];
    const key = replayDecisionKey(turn);
    if (seen.has(key)) continue;
    seen.add(key);
    const canonicalCandidate = canonicalTraceTimestamps.has(replayTimestampKey(turn.ts))
      ? turn
      : turns.find(
          (candidate) =>
            replayDecisionKey(candidate) === key &&
            canonicalTraceTimestamps.has(replayTimestampKey(candidate.ts)),
        );
    selected.push(canonicalCandidate || turn);
    if (selected.length >= limit) break;
  }
  return selected;
}

function DecisionTracePanel({ trace }: { trace: DecisionTrace }) {
  const retrieval = trace.retrieval;
  const operations = trace.operations ?? [];
  if (!retrieval && operations.length === 0) return null;
  return (
    <div
      style={{
        background: '#f7f4ec',
        border: '1px solid #e2dccb',
        borderRadius: 12,
        padding: '0.7rem',
      }}
    >
      <strong>Decision operations</strong>
      {retrieval ? (
        <p style={{ color: '#5c5548', fontSize: 13, margin: '0.35rem 0' }}>
          retrieval {retrieval.status || 'unknown'} · memory {retrieval.counts?.memory ?? 0} ·
          knowledge {retrieval.counts?.knowledge ?? 0} · prior turns{' '}
          {retrieval.counts?.conversation ?? 0}
          {retrieval.token_savings?.tokens_saved
            ? ` · ${retrieval.token_savings.tokens_saved} tokens not replayed`
            : ''}
        </p>
      ) : null}
      {operations.length ? (
        <ol style={{ margin: '0.35rem 0 0', paddingLeft: '1.2rem' }}>
          {operations.slice(0, 8).map((operation, index) => (
            <li key={`${operation.tool}-${index}`} style={{ fontSize: 13, marginTop: 4 }}>
              <code>{operation.tool || 'operation'}</code> · {operation.kind || 'step'} ·{' '}
              {operation.status || 'unknown'}
              {typeof operation.result_count === 'number'
                ? ` · ${operation.result_count} result(s)`
                : ''}
              {typeof operation.selected_count === 'number' &&
              operation.selected_count !== operation.result_count
                ? `, ${operation.selected_count} selected`
                : ''}
              {typeof operation.input_tokens === 'number'
                ? ` · ${operation.input_tokens} in / ${operation.output_tokens ?? 0} out tokens`
                : ''}
              {operation.detail ? ` — ${operation.detail}` : ''}
            </li>
          ))}
        </ol>
      ) : null}
      {retrieval?.citations?.length ? (
        <details style={{ fontSize: 13, marginTop: '0.45rem' }}>
          <summary>Selected evidence citations ({retrieval.citations.length})</summary>
          <ul style={{ marginBottom: 0 }}>
            {retrieval.citations.slice(0, 6).map((citation) => (
              <li key={`${citation.kind}-${citation.id}`}>
                <strong>{citation.kind}</strong> <code>{citation.id}</code> — {citation.text}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </div>
  );
}

export function ContextconLiveTrace() {
  const [decision, setDecision] = useState<DecisionResponse | null>(null);
  const [replay, setReplay] = useState<ReplayResponse | null>(null);
  const [artifact, setArtifact] = useState<ArtifactResponse | null>(null);
  const [artifactKey, setArtifactKey] = useState('');
  const [learnings, setLearnings] = useState<LearningsResponse | null>(null);
  const [promotion, setPromotion] = useState<PromotionResponse | null>(null);
  const [ablation, setAblation] = useState<AblationResponse | null>(null);
  const [audit, setAudit] = useState<AuditResponse | null>(null);
  const [busy, setBusy] = useState<
    'decision' | 'replay' | 'artifact' | 'learnings' | 'promote' | 'ablation' | 'audit' | null
  >(null);
  const [error, setError] = useState('');

  async function runDecision() {
    setBusy('decision');
    setError('');
    let baselineTurns = replay?.turn_count;
    try {
      if (baselineTurns == null) {
        try {
          const initialReplay = await postJson<ReplayResponse>('/api/contextcon/replay');
          setReplay(initialReplay);
          baselineTurns = initialReplay.turn_count ?? 0;
        } catch {
          baselineTurns = 0;
        }
      }
      const result = await postJson<DecisionResponse>('/api/contextcon/decision');
      setDecision(result);
      void pollReplayForNewTurn(baselineTurns ?? 0);
    } catch {
      setError(
        'The live decision endpoint did not answer. The static evidence below remains available.',
      );
    } finally {
      setBusy(null);
    }
  }

  async function loadReplay(): Promise<ReplayResponse | null> {
    setBusy('replay');
    setError('');
    setArtifact(null);
    try {
      const result = await postJson<ReplayResponse>('/api/contextcon/replay');
      setReplay(result);
      return result;
    } catch {
      setError(
        'The live replay endpoint did not answer. The benchmark evidence below remains available.',
      );
      return null;
    } finally {
      setBusy(null);
    }
  }

  async function pollReplayForNewTurn(baselineTurns: number) {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      await new Promise((resolve) => window.setTimeout(resolve, 2000));
      const result = await loadReplay();
      if ((result?.turn_count ?? 0) > baselineTurns) return;
    }
  }

  async function loadLearnings() {
    setBusy('learnings');
    setError('');
    setPromotion(null);
    try {
      const result = await postJson<LearningsResponse>('/api/contextcon/learnings');
      setLearnings(result);
    } catch {
      setError('The pending-learnings endpoint did not answer.');
    } finally {
      setBusy(null);
    }
  }

  async function promoteLearning(memoryId: string) {
    const confirmed = window.confirm(
      'Promote this synthetic lesson into collective memory? This cannot be undone.',
    );
    if (!confirmed) return;
    setBusy('promote');
    setError('');
    try {
      const result = await postJson<PromotionResponse>('/api/contextcon/promote', {
        memory_id: memoryId,
        reviewer: 'ContextCon judge',
      });
      setPromotion(result);
      if (result.promoted) void loadLearnings();
    } catch {
      setError('The human-reviewed promotion endpoint did not answer.');
    } finally {
      setBusy(null);
    }
  }

  async function runAblation() {
    setBusy('ablation');
    setError('');
    try {
      const result = await postJson<AblationResponse>('/api/contextcon/ablation');
      setAblation(result);
    } catch {
      setError('The memory comparison endpoint did not answer.');
    } finally {
      setBusy(null);
    }
  }

  async function generateAudit() {
    setBusy('audit');
    setError('');
    try {
      const result = await postJson<AuditResponse>('/api/contextcon/audit');
      setAudit(result);
    } catch {
      setError('The audit endpoint did not answer.');
    } finally {
      setBusy(null);
    }
  }

  async function verifyArtifact(turn: ReplayTurn) {
    if (!turn.artifact_hash) return;
    setBusy('artifact');
    setError('');
    setArtifactKey(turn.artifact_hash);
    try {
      const result = await postJson<ArtifactResponse>('/api/contextcon/artifact', {
        content_hash: turn.artifact_hash,
        conversation_id: turn.conversation_id,
      });
      setArtifact(result);
    } catch {
      setArtifact(null);
      setError('The artifact endpoint did not answer. The hash remains visible in the trace.');
    } finally {
      setBusy(null);
    }
  }

  const turns = canonicalReplayTurns(replay?.turns ?? []);

  return (
    <section
      style={{
        background: '#f1eadb',
        border: '1px solid #d8ceb8',
        borderRadius: 24,
        marginTop: '2rem',
        padding: '1.25rem',
      }}
    >
      <div
        style={{
          alignItems: 'center',
          display: 'flex',
          flexWrap: 'wrap',
          gap: '0.8rem',
          justifyContent: 'space-between',
        }}
      >
        <div>
          <p
            style={{
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.08em',
              margin: 0,
              textTransform: 'uppercase',
            }}
          >
            Live synthetic demo
          </p>
          <h2 style={{ fontSize: '1.45rem', margin: '0.35rem 0 0' }}>
            Make one decision, then inspect why it happened
          </h2>
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.6rem' }}>
          <button disabled={busy !== null} onClick={runDecision} style={buttonStyle} type="button">
            {busy === 'decision' ? 'Running…' : 'Run Wingman decision'}
          </button>
          <button
            disabled={busy !== null}
            onClick={loadReplay}
            style={secondaryButtonStyle}
            type="button"
          >
            {busy === 'replay' ? 'Loading…' : 'Replay traced decisions'}
          </button>
          <button
            disabled={busy !== null}
            onClick={runAblation}
            style={secondaryButtonStyle}
            type="button"
          >
            {busy === 'ablation' ? 'Comparing…' : 'Compare memory on/off'}
          </button>
          <button
            disabled={busy !== null}
            onClick={loadLearnings}
            style={secondaryButtonStyle}
            type="button"
          >
            {busy === 'learnings' ? 'Loading…' : 'Review memory promotion'}
          </button>
          <button
            disabled={busy !== null}
            onClick={generateAudit}
            style={secondaryButtonStyle}
            type="button"
          >
            {busy === 'audit' ? 'Generating…' : 'Generate audit artifact'}
          </button>
        </div>
      </div>
      <p style={{ marginBottom: 0 }}>
        The button uses only the fixed synthetic Dana Whitfield scenario. It does not accept
        free-form judge input, and the demo endpoint is rate-limited. Replay loads automatically
        after a decision; use the replay button to refresh it later.
      </p>
      {error ? <p style={{ color: '#8b2d20', fontWeight: 700 }}>{error}</p> : null}

      {decision ? (
        <div style={{ ...cardStyle, marginTop: '1rem' }}>
          <p
            style={{
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.08em',
              margin: 0,
              textTransform: 'uppercase',
            }}
          >
            Wingman output
          </p>
          <p style={{ fontSize: '1.05rem', fontWeight: 650, lineHeight: 1.5 }}>
            {decision.reply || decision.reason || 'No reply returned.'}
          </p>
        </div>
      ) : null}

      {ablation ? (
        <div style={{ ...cardStyle, marginTop: '1rem' }}>
          <p
            style={{
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.08em',
              margin: 0,
              textTransform: 'uppercase',
            }}
          >
            Memory causal comparison
          </p>
          <div
            style={{
              display: 'grid',
              gap: '0.8rem',
              gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
              marginTop: '0.7rem',
            }}
          >
            <div>
              <strong>Memory on</strong>
              <p style={{ margin: '0.25rem 0' }}>{ablation.memory_on?.reply || '—'}</p>
              <p style={{ color: '#5c5548', fontSize: 13, margin: 0 }}>
                recall {ablation.memory_on?.recall_status || 'unknown'} ·{' '}
                {ablation.memory_on?.memory_count ?? 0} memories ·{' '}
                {ablation.memory_on?.knowledge_count ?? 0} knowledge ·{' '}
                {ablation.memory_on?.prior_turn_count ?? 0} prior turns
              </p>
            </div>
            <div>
              <strong>Memory off</strong>
              <p style={{ margin: '0.25rem 0' }}>{ablation.memory_off?.reply || '—'}</p>
              <p style={{ color: '#5c5548', fontSize: 13, margin: 0 }}>
                {ablation.memory_off?.recall_reason || 'memory ablated'} · no shared-memory
                retrieval or writeback
              </p>
            </div>
          </div>
          {ablation.artifact?.content_hash ? (
            <p style={{ fontFamily: 'ui-monospace, monospace', fontSize: 12, marginBottom: 0 }}>
              comparison artifact: {ablation.artifact.content_hash.slice(0, 20)}…{' '}
              {ablation.artifact.confirmed ? 'hash-confirmed' : 'written'}
            </p>
          ) : null}
        </div>
      ) : null}

      {learnings ? (
        <div style={{ ...cardStyle, marginTop: '1rem' }}>
          <p
            style={{
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.08em',
              margin: 0,
              textTransform: 'uppercase',
            }}
          >
            Human-reviewed promotion into collective memory
          </p>
          <p style={{ color: '#5c5548', fontSize: 14 }}>
            Meko keeps new lessons private until a human approves them. Approving one here is
            intentionally irreversible; the backend first writes a hash-addressed review
            certificate, then calls Meko's promotion API.
          </p>
          {(learnings.learnings ?? []).length ? (
            <div style={{ display: 'grid', gap: '0.6rem' }}>
              {(learnings.learnings ?? []).map((learning) => (
                <div
                  key={learning.id}
                  style={{ background: '#f7f4ec', borderRadius: 12, padding: '0.7rem' }}
                >
                  <p style={{ margin: 0 }}>{learning.text}</p>
                  <button
                    disabled={busy !== null || !learning.id}
                    onClick={() => learning.id && promoteLearning(learning.id)}
                    style={{
                      ...secondaryButtonStyle,
                      fontSize: 12,
                      marginTop: '0.5rem',
                      padding: '0.42rem 0.7rem',
                    }}
                    type="button"
                  >
                    {busy === 'promote' ? 'Promoting…' : 'Approve and promote'}
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ marginBottom: 0 }}>
              No matching synthetic lessons are currently waiting; prior approved lessons may
              already be collective.
            </p>
          )}
          {promotion ? (
            <p style={{ color: promotion.promoted ? '#216e3d' : '#8b2d20', fontWeight: 700 }}>
              {promotion.promoted
                ? `Promoted ${promotion.memory_id}. Review certificate ${
                    promotion.review_artifact?.content_hash?.slice(0, 16) || ''
                  }…`
                : promotion.reason || 'Not promoted.'}
            </p>
          ) : null}
        </div>
      ) : null}

      {audit ? (
        <div style={{ ...cardStyle, marginTop: '1rem' }}>
          <strong>Audit artifact:</strong>{' '}
          {audit.generated
            ? `${audit.artifact?.content_hash || 'written'} · ${
                audit.distinct_decisions ?? 0
              } distinct decisions · ${audit.messages ?? 0} traced turns · ${
                audit.llm_calls ?? 0
              } token observations`
            : audit.reason || 'not generated'}
        </div>
      ) : null}

      {replay ? (
        <div style={{ marginTop: '1rem' }}>
          <div style={cardStyle}>
            <strong>Trace status:</strong> {replay.status || 'unknown'} ·{' '}
            <strong>{replay.turn_count ?? 0}</strong> source turns across{' '}
            <strong>{replay.conversation_count ?? 0}</strong> agent conversations · showing{' '}
            <strong>{turns.length}</strong> newest distinct decisions
            {replay.agents?.length ? ` · ${replay.agents.join(', ')}` : ''}
            {replay.reason ? ` · ${replay.reason}` : ''}
            <div style={{ color: '#6a604f', fontSize: 12, marginTop: '0.45rem' }}>
              Canonical YSQL/audit evidence freezes the original 32-turn episode. A larger live
              source count includes repeated judge-control exercise retained in Meko history;
              comparison writeback is now ephemeral, so new comparisons no longer alter it. When
              duplicates exist, the rows below prefer exact canonical traced timestamps from the
              validated SQL index.
            </div>
          </div>
          <div style={{ display: 'grid', gap: '0.8rem', marginTop: '0.8rem' }}>
            {turns.map((turn, index) => (
              <details
                key={`${turn.ts}-${turn.agent}-${index}`}
                open={index === 0}
                style={cardStyle}
              >
                <summary style={{ cursor: 'pointer', fontWeight: 700 }}>
                  {turn.agent || 'agent'} · {(turn.input || 'decision').slice(0, 110)}
                  {(turn.input || '').length > 110 ? '…' : ''}
                  {turn.workflow_stage ? ` · ${turn.workflow_stage}` : ''}
                </summary>
                <p
                  style={{
                    fontSize: 12,
                    fontWeight: 800,
                    letterSpacing: '0.08em',
                    margin: 0,
                    textTransform: 'uppercase',
                  }}
                >
                  {turn.agent || 'agent'} · {turn.ts || 'undated'}
                  {turn.workflow_stage ? ` · resumed stage: ${turn.workflow_stage}` : ''}
                </p>
                <div style={{ display: 'grid', gap: '0.65rem', marginTop: '0.7rem' }}>
                  <div>
                    <strong>Input</strong>
                    <p style={{ margin: '0.2rem 0 0' }}>{turn.input || '—'}</p>
                  </div>
                  <div>
                    <strong>Reasoning recorded in Meko</strong>
                    <p style={{ margin: '0.2rem 0 0' }}>{turn.reasoning || '—'}</p>
                  </div>
                  <div>
                    <strong>Output</strong>
                    <p style={{ margin: '0.2rem 0 0' }}>{turn.output || '—'}</p>
                  </div>
                  {turn.decision_trace ? <DecisionTracePanel trace={turn.decision_trace} /> : null}
                  {turn.citation_ids?.length || turn.artifact_hash ? (
                    <div>
                      <p
                        style={{
                          color: '#5c5548',
                          fontFamily: 'ui-monospace, monospace',
                          fontSize: 12,
                          margin: 0,
                        }}
                      >
                        {turn.citation_ids?.length
                          ? `citations: ${turn.citation_ids.join(', ')}`
                          : ''}
                        {turn.citation_ids?.length && turn.artifact_hash ? ' · ' : ''}
                        {turn.artifact_hash ? `artifact: ${turn.artifact_hash.slice(0, 16)}…` : ''}
                      </p>
                      {turn.artifact_hash ? (
                        <button
                          disabled={busy !== null}
                          onClick={() => verifyArtifact(turn)}
                          style={{
                            ...secondaryButtonStyle,
                            fontSize: 12,
                            marginTop: '0.45rem',
                            padding: '0.42rem 0.7rem',
                          }}
                          type="button"
                        >
                          {busy === 'artifact' && artifactKey === turn.artifact_hash
                            ? 'Verifying…'
                            : 'Verify artifact hash'}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              </details>
            ))}
          </div>
          {artifact ? (
            <div style={{ ...cardStyle, marginTop: '0.8rem' }}>
              <p
                style={{
                  fontSize: 12,
                  fontWeight: 800,
                  letterSpacing: '0.08em',
                  margin: 0,
                  textTransform: 'uppercase',
                }}
              >
                Artifact readback
              </p>
              <p style={{ marginBottom: '0.4rem' }}>
                <strong>{artifact.artifact?.filename || 'artifact'}</strong> ·{' '}
                {artifact.artifact?.verified ? 'SHA-256 verified' : 'not verified'} ·{' '}
                {artifact.artifact?.size_bytes ?? 0} bytes
                {artifact.reason ? ` · ${artifact.reason}` : ''}
              </p>
              {artifact.artifact?.text ? (
                <pre
                  style={{
                    background: '#f7f4ec',
                    borderRadius: 12,
                    fontSize: 12,
                    maxHeight: 260,
                    overflow: 'auto',
                    padding: '0.8rem',
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {artifact.artifact.text}
                </pre>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
