'use client';

import { useState } from 'react';

type DecisionResponse = {
  reply?: string;
  degraded?: boolean;
  reason?: string;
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

export function ContextconLiveTrace() {
  const [decision, setDecision] = useState<DecisionResponse | null>(null);
  const [replay, setReplay] = useState<ReplayResponse | null>(null);
  const [artifact, setArtifact] = useState<ArtifactResponse | null>(null);
  const [artifactKey, setArtifactKey] = useState('');
  const [busy, setBusy] = useState<'decision' | 'replay' | 'artifact' | null>(null);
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

  const turns = replay?.turns ?? [];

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

      {replay ? (
        <div style={{ marginTop: '1rem' }}>
          <div style={cardStyle}>
            <strong>Trace status:</strong> {replay.status || 'unknown'} ·{' '}
            <strong>{replay.turn_count ?? 0}</strong> turns across{' '}
            <strong>{replay.conversation_count ?? 0}</strong> agent conversations
            {replay.agents?.length ? ` · ${replay.agents.join(', ')}` : ''}
            {replay.reason ? ` · ${replay.reason}` : ''}
          </div>
          <div style={{ display: 'grid', gap: '0.8rem', marginTop: '0.8rem' }}>
            {turns.map((turn, index) => (
              <article key={`${turn.ts}-${turn.agent}-${index}`} style={cardStyle}>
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
              </article>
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
