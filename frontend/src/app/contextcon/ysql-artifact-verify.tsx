'use client';

import { useState } from 'react';

type ArtifactResponse = {
  found?: boolean;
  degraded?: boolean;
  reason?: string;
  artifact?: {
    filename?: string;
    size_bytes?: number;
    verified?: boolean;
    text?: string;
  };
};

export function YsqlArtifactVerify({ hash, label }: { hash: string; label: string }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ArtifactResponse | null>(null);

  async function verify() {
    setBusy(true);
    try {
      const response = await fetch('/api/contextcon/artifact', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ content_hash: hash }),
      });
      setResult((await response.json()) as ArtifactResponse);
    } catch {
      setResult({ found: false, degraded: true, reason: 'artifact endpoint unreachable' });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ display: 'inline-block', marginRight: '0.55rem' }}>
      <button
        disabled={busy}
        onClick={verify}
        style={{
          background: '#fffaf0',
          border: '1px solid #2d2a24',
          borderRadius: 999,
          color: '#2d2a24',
          cursor: 'pointer',
          fontSize: 12,
          fontWeight: 700,
          padding: '0.42rem 0.7rem',
        }}
        type="button"
      >
        {busy ? 'Verifying…' : `Verify ${label}`}
      </button>
      {result ? (
        <span style={{ fontSize: 12, marginLeft: '0.4rem' }}>
          {result.artifact?.verified
            ? `${result.artifact.filename || label} SHA-256 verified · ${result.artifact.size_bytes ?? 0} bytes`
            : result.reason || 'not verified'}
        </span>
      ) : null}
      {result?.artifact?.text ? (
        <details style={{ fontSize: 12, marginTop: '0.45rem' }}>
          <summary>Inspect {label} content</summary>
          <pre
            style={{
              background: '#f7f4ec',
              borderRadius: 12,
              maxHeight: 260,
              overflow: 'auto',
              padding: '0.8rem',
              whiteSpace: 'pre-wrap',
            }}
          >
            {result.artifact.text}
          </pre>
        </details>
      ) : null}
    </div>
  );
}
