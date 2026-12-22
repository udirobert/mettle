import type { Metadata } from 'next';

import { ContextconLiveTrace } from './live-trace';
import { ContextconYsqlPanel } from './ysql-panel';

export const metadata: Metadata = {
  title: 'Mettle Remembered — ContextCon',
  description:
    'Five conversation agents share one Meko datapack, with replayable input → reasoning → output evidence, a YugabyteDB/YSQL audit proof, and a measured 10×10 token benchmark.',
};

const sectionStyle = {
  borderTop: '1px solid #ded5c3',
  marginTop: '2rem',
  paddingTop: '1.5rem',
} as const;

const tableCell = {
  borderBottom: '1px solid #e6decd',
  padding: '0.55rem 0.7rem 0.55rem 0',
  textAlign: 'left',
  verticalAlign: 'top',
} as const;

const numberCell = { ...tableCell, textAlign: 'right' } as const;

const headingStyle = {
  fontSize: '1.45rem',
  letterSpacing: '-0.025em',
  margin: '0 0 0.75rem',
} as const;

export default function ContextconPage() {
  return (
    <main
      style={{
        background: '#f7f4ec',
        color: '#2d2a24',
        fontFamily: 'system-ui, sans-serif',
        lineHeight: 1.55,
        minHeight: '100vh',
      }}
    >
      <div style={{ margin: '0 auto', maxWidth: 980, padding: '3rem 1.5rem 4rem' }}>
        <p
          style={{
            fontSize: 12,
            fontWeight: 800,
            letterSpacing: '0.09em',
            marginBottom: '0.8rem',
            textTransform: 'uppercase',
          }}
        >
          ContextCon · Show Your Work
        </p>
        <h1
          style={{
            fontSize: 'clamp(2rem, 6vw, 4rem)',
            letterSpacing: '-0.045em',
            lineHeight: 0.98,
            margin: 0,
          }}
        >
          Mettle Remembered
        </h1>
        <p style={{ fontSize: '1.22rem', maxWidth: 760 }}>
          Five agents for one high-stakes conversation — Scout, Coach, Opponent, Wingman, and
          Debrief — share one Meko datapack. The important part is not only that they remember: a
          judge can replay the input, reasoning, output, citations, artifacts, token cost, and audit
          trail behind a recommendation.
        </p>
        <p>
          <a href="/">Open the product</a>
          {' · '}
          <a href="https://github.com/udirobert/mettle/blob/main/docs/CONTEXTCON.md">
            Evidence documentation
          </a>
          {' · '}
          <a href="https://github.com/udirobert/mettle/tree/main/docs/contextcon-final-glm5p3-10x10">
            Raw benchmark artifacts
          </a>
          {' · '}
          <a href="https://github.com/udirobert/mettle/tree/main/docs/contextcon-demo-episode">
            Cross-agent episode evidence
          </a>
        </p>

        <section style={sectionStyle}>
          <h2 style={headingStyle}>Judge in two minutes</h2>
          <ol style={{ paddingLeft: '1.25rem' }}>
            <li>Run the synthetic Wingman decision below; replay refreshes automatically.</li>
            <li>
              Follow input → reasoning → output, retrieval/write operations, citations, and token
              use.
            </li>
            <li>
              Compare memory on/off, review one pending lesson, or generate the audit artifact.
            </li>
            <li>
              Inspect the YSQL decision hash index, verify one artifact hash, then check the
              measured 10×10 token table.
            </li>
          </ol>
        </section>

        <ContextconLiveTrace />

        <ContextconYsqlPanel />

        <section style={sectionStyle}>
          <h2 style={headingStyle}>Governance, causality, and resume evidence</h2>
          <div
            style={{
              display: 'grid',
              gap: '0.9rem',
              gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            }}
          >
            <div>
              <h3 style={{ marginBottom: '0.35rem' }}>Operation-granular traces</h3>
              <p style={{ marginTop: 0 }}>
                New decisions carry a compact operation timeline: broad retrieval, targeted
                memory/knowledge retrieval, memory and artifact writes, and provider-reported
                generation tokens. The ten-decision matrix includes Coach, Opponent, Debrief, and
                seven distinct live Wingman decisions.
              </p>
            </div>
            <div>
              <h3 style={{ marginBottom: '0.35rem' }}>Human-approved collective memory</h3>
              <p style={{ marginTop: 0 }}>
                Lessons begin as private memories. The review button above lists pending synthetic
                lessons; only an explicit human click writes a hash-addressed review certificate and
                calls Meko&apos;s irreversible promotion API.
              </p>
            </div>
            <div>
              <h3 style={{ marginBottom: '0.35rem' }}>Checkpoint/resume</h3>
              <p style={{ marginTop: 0 }}>
                A Coach process checkpointed its state as a memory plus hash-addressed artifact and
                exited before Wingman. A second process verified the artifact and continued without
                rerunning Coach; replay marks that turn with its resumed workflow stage.
              </p>
            </div>
            <div>
              <h3 style={{ marginBottom: '0.35rem' }}>Memory causality</h3>
              <p style={{ marginTop: 0 }}>
                The comparison button runs the same fixed Wingman input twice. The memory-off arm
                cannot retrieve or write shared memory; the resulting outputs and evidence counts
                are stored as one hash-addressed comparison artifact.
              </p>
            </div>
          </div>
          <p>
            Direct AMP/YSQL inside the Meko datapack is still a verified blocker rather than an
            inflated claim: the authenticated owner can read the demo datapack, but Meko Cloud
            returned not-found for AMP discovery and exposed no YSQL connection fields. Separately,
            the YugabyteDB/YSQL panel above shows a real external audit index validated against the
            same Meko replay, with exact evidence hashes and explicit owner scoping.
          </p>
        </section>

        <section style={sectionStyle}>
          <h2 style={headingStyle}>The decision being explained</h2>
          <p>
            Dana Whitfield, the user&apos;s synthetic manager, says cash cannot move this cycle. A
            context-free assistant often concedes or gives generic negotiation advice. Mettle&apos;s
            Wingman should instead use three pieces of prior context: the senior title can move
            faster than cash, above-band cash requires VP sign-off, and the user should preserve a
            dated written cash review rather than trade it away.
          </p>
          <p>
            The recorded reasoning is deliberately explicit: cash is treated as a process
            constraint, so the recommended ask is the senior title now plus a dated cash review
            naming the VP sign-off criteria. That is the “why” a non-engineer can follow.
          </p>
        </section>

        <section style={sectionStyle}>
          <h2 style={headingStyle}>Measured token efficiency</h2>
          <p>
            Final benchmark: 10 baseline runs and 10 Meko runs, four agents per run, same frozen
            input set, live Meko Cloud, live Fireworks <code>glm-5p3</code>, provider-reported
            usage, temperature 0.
          </p>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ borderCollapse: 'collapse', minWidth: 680, width: '100%' }}>
              <thead>
                <tr>
                  <th style={tableCell}>Metric</th>
                  <th style={numberCell}>Baseline</th>
                  <th style={numberCell}>Meko</th>
                  <th style={numberCell}>Result</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td style={tableCell}>Mean total tokens / run</td>
                  <td style={numberCell}>44,067</td>
                  <td style={numberCell}>10,278</td>
                  <td style={numberCell}>
                    <strong>4.29× reduction</strong>
                  </td>
                </tr>
                <tr>
                  <td style={tableCell}>Mean input tokens / run</td>
                  <td style={numberCell}>41,279</td>
                  <td style={numberCell}>7,512</td>
                  <td style={numberCell}>
                    <strong>5.49× reduction</strong>
                  </td>
                </tr>
                <tr>
                  <td style={tableCell}>Mean cost / run</td>
                  <td style={numberCell}>$0.07006</td>
                  <td style={numberCell}>$0.02269</td>
                  <td style={numberCell}>
                    <strong>3.09× reduction</strong>
                  </td>
                </tr>
                <tr>
                  <td style={tableCell}>Mean deterministic quality</td>
                  <td style={numberCell}>0.931</td>
                  <td style={numberCell}>0.950</td>
                  <td style={numberCell}>+0.019, no degradation</td>
                </tr>
                <tr>
                  <td style={tableCell}>Mean model latency</td>
                  <td style={numberCell}>14.28s</td>
                  <td style={numberCell}>13.68s</td>
                  <td style={numberCell}>slightly favors Meko</td>
                </tr>
                <tr>
                  <td style={tableCell}>Mean wall latency</td>
                  <td style={numberCell}>14.36s</td>
                  <td style={numberCell}>26.93s</td>
                  <td style={numberCell}>sync memory overhead visible</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p>
            The quality score is a transparent context-retention regression rubric, not a claim that
            every answer is universally better. The wall-clock cost is reported because synchronous
            retrieval, writes, artifacts, audit reconstruction, and token tracking are real
            architectural overhead. There were 27.6 mean MCP operations per Meko run and zero
            transport/operation errors.
          </p>
        </section>

        <section style={sectionStyle}>
          <h2 style={headingStyle}>Meko and audit surfaces used</h2>
          <ul>
            <li>
              <strong>Conversations:</strong> every agent turn stores input, output, reasoning,
              plan, scenario, counterpart, and role metadata.
            </li>
            <li>
              <strong>Memory:</strong> quote-verified commitments, debrief lessons, preferences, and
              process constraints are shared across agents.
            </li>
            <li>
              <strong>Knowledge:</strong> negotiation playbooks are indexed once and selectively
              retrieved instead of pasted into every prompt.
            </li>
            <li>
              <strong>Artifacts:</strong> Coach council briefs, Debrief reports, and audit reports
              are hash-addressed and verified locally on readback.
            </li>
            <li>
              <strong>Decision traces:</strong> <code>/meko/replay</code> reconstructs the
              cross-agent input → reasoning → output chain, including bounded retrieval, memory,
              artifact, workflow-stage, and token-operation metadata.
            </li>
            <li>
              <strong>Token accounting:</strong> provider-measured usage is attached to turns
              through <code>track_token_usage</code> and rendered inside each decision trace.
            </li>
            <li>
              <strong>Collective memory promotion:</strong> pending lessons require explicit human
              approval before Mettle calls Meko's <code>memory_promote</code> REST surface.
            </li>
            <li>
              <strong>Checkpoint artifacts:</strong> resumable workflow state is stored as a memory
              pointer plus a hash-addressed JSON artifact, then verified before continuation.
            </li>
            <li>
              <strong>Self-learning:</strong> a weak Wingman search improved from 0.37 to 0.6758
              after memory and knowledge remediation, verified through{' '}
              <code>selflearning_verify</code>.
            </li>
            <li>
              <strong>Keyed-back YugabyteDB/YSQL audit index:</strong> twelve canonical synthetic
              decisions, including checkpointed resume stages, were indexed in a real YSQL engine
              with zero missing rows and zero evidence-hash mismatches.
            </li>
          </ul>
        </section>

        <section style={sectionStyle}>
          <h2 style={headingStyle}>Scope and disclosure</h2>
          <p>
            Dana Whitfield and Meridian Labs are synthetic. Mettle existed before ContextCon as a
            conversation-agent product; the ContextCon work is the shared Meko context layer,
            replay/audit surface, YugabyteDB/YSQL audit export, token instrumentation, benchmark
            harness, self-learning remediation, and documentation. That boundary is disclosed in the
            repository rather than presenting the pre-existing product alone as new work.
          </p>
          <p>
            <a href="https://github.com/udirobert/mettle/blob/main/docs/CONTEXTCON.md">
              Read the full evidence document
            </a>
            {' · '}
            <a href="/">Open Mettle</a>
          </p>
        </section>
      </div>
    </main>
  );
}
