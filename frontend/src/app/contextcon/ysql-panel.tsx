import { contextconYsqlEvidence as evidence } from '@/lib/contextcon-ysql-evidence';

import { YsqlArtifactVerify } from './ysql-artifact-verify';

const panelStyle = {
  background: '#fffdf7',
  border: '1px solid #e2dccb',
  borderRadius: 18,
  padding: '1rem',
} as const;

const tableCell = {
  borderBottom: '1px solid #e6decd',
  padding: '0.45rem 0.65rem 0.45rem 0',
  textAlign: 'left',
  verticalAlign: 'top',
} as const;

const numberCell = { ...tableCell, textAlign: 'right' } as const;

function shortHash(value: string | null | undefined, length = 18) {
  if (!value) return '—';
  return `${value.slice(0, length)}…`;
}

export function ContextconYsqlPanel() {
  const decisionsByAgent = evidence.queries.decisions_by_agent.rows;
  const decisionRows = evidence.queries.decision_hash_index.rows;
  const checkpoints = evidence.queries.checkpoint_stages.rows;
  const artifactReferences = evidence.queries.artifact_references.rows;
  const engine = evidence.engineVersion.split(' on ')[0];

  return (
    <section
      id="ysql-evidence"
      style={{
        borderTop: '1px solid #ded5c3',
        marginTop: '2rem',
        paddingTop: '1.5rem',
      }}
    >
      <p
        style={{
          color: '#625844',
          fontSize: 12,
          fontWeight: 800,
          letterSpacing: '0.09em',
          marginBottom: '0.55rem',
          textTransform: 'uppercase',
        }}
      >
        YugabyteDB / YSQL audit evidence
      </p>
      <h2 style={{ fontSize: '1.45rem', letterSpacing: '-0.025em', margin: '0 0 0.75rem' }}>
        SQL-visible decision hashes, without making SQL a second memory system
      </h2>
      <p style={{ maxWidth: 820 }}>
        Meko remains the context and memory system of record. A separate YugabyteDB/YSQL schema
        indexes the newest distinct decisions from the synthetic replay: normalized decision keys,
        agent and conversation references, operation counts, token totals, artifact references,
        checkpoint stages, and SHA-256 evidence hashes. The export is owner-gated to{' '}
        <code>c_contextcon_demo</code>; ordinary Mettle user content is not copied into a central
        SQL audit database.
      </p>

      <div
        style={{
          display: 'grid',
          gap: '0.9rem',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          marginTop: '1rem',
        }}
      >
        <div style={panelStyle}>
          <strong>Exact hash verification</strong>
          <p style={{ fontSize: '1.65rem', fontWeight: 800, margin: '0.3rem 0' }}>
            {evidence.exactHashMatch ? '0 mismatches' : 'mismatch'}
          </p>
          <p style={{ color: '#5c5548', fontSize: 13, margin: 0 }}>
            {evidence.canonicalDecisions} canonical decisions indexed from{' '}
            {evidence.sourceReplayTurns} replayed turns · {evidence.missingInYsql} missing in YSQL
          </p>
        </div>
        <div style={panelStyle}>
          <strong>Validated engine</strong>
          <p style={{ fontSize: '1.05rem', fontWeight: 750, margin: '0.3rem 0' }}>{engine}</p>
          <p style={{ color: '#5c5548', fontSize: 13, margin: 0 }}>
            isolated validation database · credentials intentionally absent from the evidence bundle
          </p>
        </div>
        <div style={panelStyle}>
          <strong>Run identity</strong>
          <p
            style={{
              fontFamily: 'ui-monospace, monospace',
              fontSize: 12,
              margin: '0.45rem 0 0.2rem',
              overflowWrap: 'anywhere',
            }}
          >
            sync {evidence.syncId}
          </p>
          <p
            style={{
              color: '#5c5548',
              fontFamily: 'ui-monospace, monospace',
              fontSize: 12,
              margin: 0,
              overflowWrap: 'anywhere',
            }}
          >
            run hash {shortHash(evidence.runHash, 28)}
          </p>
        </div>
      </div>

      <div
        style={{
          display: 'grid',
          gap: '0.9rem',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          marginTop: '0.9rem',
        }}
      >
        <div style={panelStyle}>
          <h3 style={{ margin: '0 0 0.55rem' }}>Fixed query: decisions by agent</h3>
          <table style={{ borderCollapse: 'collapse', width: '100%' }}>
            <thead>
              <tr>
                <th style={tableCell}>Agent</th>
                <th style={numberCell}>Decisions</th>
                <th style={numberCell}>Tokens</th>
                <th style={numberCell}>Operation-traced</th>
              </tr>
            </thead>
            <tbody>
              {decisionsByAgent.map((row) => (
                <tr key={row[0]}>
                  <td style={tableCell}>{row[0]}</td>
                  <td style={numberCell}>{row[1]}</td>
                  <td style={numberCell}>{row[2].toLocaleString()}</td>
                  <td style={numberCell}>{row[3]}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p style={{ color: '#5c5548', fontSize: 13, marginBottom: 0 }}>
            Checkpointed workflow stages are distinct decision instances, so the index contains both
            normal and resumed Coach/Wingman turns.
          </p>
        </div>

        <div style={panelStyle}>
          <h3 style={{ margin: '0 0 0.55rem' }}>Checkpoint stages visible in SQL</h3>
          {checkpoints.length ? (
            <ul style={{ marginTop: 0, paddingLeft: '1.1rem' }}>
              {checkpoints.map((row) => (
                <li key={`${row[0]}-${row[1]}`}>
                  <code>{row[0]}</code> · <strong>{row[1]}</strong> · {row[2]} decision
                </li>
              ))}
            </ul>
          ) : (
            <p>No checkpoint stages indexed.</p>
          )}
          <h3 style={{ margin: '0.85rem 0 0.45rem' }}>Artifact references</h3>
          <ul style={{ marginTop: 0, paddingLeft: '1.1rem' }}>
            {artifactReferences.map((row) => (
              <li key={row[0]} style={{ fontFamily: 'ui-monospace, monospace', fontSize: 12 }}>
                {shortHash(row[0], 24)} referenced {row[1]} time(s)
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div style={{ ...panelStyle, marginTop: '0.9rem' }}>
        <h3 style={{ margin: '0 0 0.55rem' }}>Decision hash index</h3>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ borderCollapse: 'collapse', minWidth: 760, width: '100%' }}>
            <thead>
              <tr>
                <th style={tableCell}>Agent</th>
                <th style={tableCell}>Evidence hash</th>
                <th style={tableCell}>Workflow</th>
                <th style={numberCell}>Ops</th>
                <th style={numberCell}>Tokens</th>
              </tr>
            </thead>
            <tbody>
              {decisionRows.map((row) => (
                <tr key={row[1]}>
                  <td style={tableCell}>{row[0]}</td>
                  <td style={{ ...tableCell, fontFamily: 'ui-monospace, monospace', fontSize: 12 }}>
                    {shortHash(row[2], 24)}
                  </td>
                  <td style={tableCell}>{row[5] || '—'}</td>
                  <td style={numberCell}>{row[6]}</td>
                  <td style={numberCell}>{row[7].toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details style={{ marginTop: '0.65rem' }}>
          <summary>Show one fixed SQL query</summary>
          <pre
            style={{
              background: '#f7f4ec',
              borderRadius: 12,
              fontSize: 12,
              overflowX: 'auto',
              padding: '0.8rem',
              whiteSpace: 'pre-wrap',
            }}
          >
            {evidence.queries.decision_hash_index.sql}
          </pre>
        </details>
      </div>

      <p style={{ marginTop: '0.9rem' }}>
        <a href="/api/contextcon/ysql">Open machine-readable evidence</a>
        {' · '}
        <a href="https://github.com/udirobert/mettle/blob/main/docs/contextcon-demo-episode/ysql/ysql-proof.md">
          Full proof
        </a>
        {' · '}
        <a href="https://github.com/udirobert/mettle/blob/main/docs/contextcon-demo-episode/ysql/schema.sql">
          SQL schema
        </a>
        {' · '}
        <a href="https://github.com/udirobert/mettle/blob/main/backend/context/ysql_audit.py">
          Audit implementation
        </a>
      </p>
      <p style={{ color: '#5c5548', fontSize: 13 }}>
        Artifact hashes stored back into Meko: JSON {shortHash(evidence.jsonArtifactHash, 20)} ·
        proof {shortHash(evidence.markdownArtifactHash, 20)}. The bounded row payloads in the JSON
        export independently recompute all 12 evidence hashes with zero mismatches using{' '}
        <a href="https://github.com/udirobert/mettle/blob/main/docs/contextcon-demo-episode/ysql/verify_hashes.py">
          the repository verifier
        </a>
        . AMP/YSQL inside the Meko datapack is still not claimed: the authenticated probe found no
        exposed connection fields. This is an external, keyed-back audit index over Meko evidence.
      </p>
      <div style={{ marginTop: '0.6rem' }}>
        <YsqlArtifactVerify hash={evidence.jsonArtifactHash} label="JSON evidence" />
        <YsqlArtifactVerify hash={evidence.markdownArtifactHash} label="Markdown proof" />
      </div>
    </section>
  );
}
