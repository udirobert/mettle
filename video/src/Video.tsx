import React from 'react';
import { Audio, Image, Text, Timegroup, Video as EFVideo } from '@editframe/react';

const agents = [
  ['Scout', 'evidence leads'],
  ['Coach', 'strategy'],
  ['Opponent', 'rehearsal'],
  ['Wingman', 'live assist'],
  ['Debrief', 'commitments'],
];

function AgentFlow({ compact = false }: { compact?: boolean }) {
  return (
    <div className="agent-flow" style={compact ? { marginTop: 34 } : undefined}>
      {agents.map(([name, role], index) => (
        <React.Fragment key={name}>
          {index > 0 ? <div className="flow-arrow">→</div> : null}
          <div className="agent-node">
            <div className="agent-name">{name}</div>
            <div className="agent-role">{role}</div>
          </div>
        </React.Fragment>
      ))}
    </div>
  );
}

export const Video = () => {
  return (
    <Timegroup
      workbench
      className="bg-black relative overflow-hidden"
      style={{ width: '1920px', height: '1080px' }}
      mode="sequence"
      overlap="0.35s"
    >
      <Timegroup mode="fixed" duration="14s" className="scene dark-scene scene-pad">
        <Audio src="/assets/audio/scene1.m4a" />
        <div className="fade-in">
          <p className="kicker">ContextCon · Show Your Work</p>
          <Text className="title-xl" split="word" stagger="90ms">
            Mettle Remembered
          </Text>
          <p className="lede">
            Five conversation agents share one durable Meko context layer — and every recommendation
            can be replayed to the evidence that shaped it.
          </p>
        </div>
        <div className="pill-row rise-in delay-1">
          <span className="pill">conversations</span>
          <span className="pill">memory</span>
          <span className="pill">knowledge</span>
          <span className="pill">artifacts</span>
          <span className="pill">decision traces</span>
          <span className="pill">memory causality</span>
          <span className="pill">human approval</span>
          <span className="pill">self-learning</span>
          <span className="pill">YSQL audit</span>
        </div>
        <div className="footer-mark">
          <span>High-stakes conversations are longitudinal.</span>
          <span>mettle-xi.vercel.app/contextcon</span>
        </div>
      </Timegroup>

      <Timegroup mode="fixed" duration="18s" className="scene cream-scene scene-pad">
        <Audio src="/assets/audio/scene2.m4a" />
        <p className="kicker">One memory, every role</p>
        <h1 className="title-lg">Five agent roles. One shared datapack.</h1>
        <AgentFlow />
        <div className="memory-bar rise-in delay-1">
          Meko datapack · owner-scoped shared context
        </div>
        <div className="readwrite-grid">
          <div className="info-card rise-in delay-2">
            <h3>Reads</h3>
            <p>
              Bounded recall of commitments, preferences, objections, playbook knowledge, and prior
              turns.
            </p>
          </div>
          <div className="info-card rise-in delay-3">
            <h3>Writes</h3>
            <p>
              Agent-attributed conversations, verified commitments, lessons, artifacts, workflow
              state, retrieval operations, and token usage.
            </p>
          </div>
        </div>
      </Timegroup>

      <Timegroup className="scene video-frame-wrap">
        <Audio src="/assets/audio/scene3.m4a" />
        <div className="browser-frame">
          <div className="browser-chrome">
            <span className="browser-dot" style={{ background: '#ef6a5e' }} />
            <span className="browser-dot" style={{ background: '#f0be4f' }} />
            <span className="browser-dot" style={{ background: '#62c454' }} />
            <span className="browser-url">mettle-xi.vercel.app/contextcon</span>
          </div>
          <EFVideo
            src="/assets/contextcon-live-demo.mp4"
            playbackRate={0.92}
            className="demo-video"
          />
        </div>
        <Text duration="5.2s" className="video-label" split="word" stagger="55ms">
          Live decision → stored turn → cross-agent replay
        </Text>
      </Timegroup>

      <Timegroup mode="fixed" duration="11.7s" className="scene dark-scene scene-pad">
        <Audio src="/assets/audio/scene4.m4a" />
        <div className="artifact-layout">
          <div className="artifact-copy fade-in">
            <p className="kicker">Artifacts</p>
            <h2 className="quote">Hash-addressed evidence, verified locally.</h2>
            <p>
              Coach and Debrief artifacts are read back by content hash. The demo checks the SHA-256
              bytes before showing the evidence.
            </p>
          </div>
          <div className="artifact-img-wrap rise-in delay-1">
            <Image duration="11s" src="/assets/artifact-verified.png" className="artifact-img" />
          </div>
        </div>
      </Timegroup>

      <Timegroup mode="fixed" duration="21.7s" className="scene cream-scene scene-pad">
        <Audio src="/assets/audio/scene5.m4a" />
        <p className="kicker">Measured, not asserted</p>
        <h1 className="title-lg">10 baseline runs. 10 Meko runs.</h1>
        <div className="metrics-grid">
          <div className="metric-card rise-in">
            <p className="metric-value">4.29×</p>
            <div className="metric-label">total-token reduction</div>
          </div>
          <div className="metric-card rise-in delay-1">
            <p className="metric-value">5.49×</p>
            <div className="metric-label">input-token reduction</div>
          </div>
          <div className="metric-card rise-in delay-2">
            <p className="metric-value">3.09×</p>
            <div className="metric-label">cost reduction</div>
          </div>
          <div className="metric-card rise-in delay-3">
            <p className="metric-value">0.950</p>
            <div className="metric-label">quality with Meko · baseline 0.931</div>
          </div>
        </div>
        <table className="benchmark-table">
          <thead>
            <tr>
              <th>Metric</th>
              <th className="num">Baseline</th>
              <th className="num">Meko</th>
              <th className="num">Result</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Mean total tokens / run</td>
              <td className="num">44,067</td>
              <td className="num">10,278</td>
              <td className="num">
                <strong>4.29× reduction</strong>
              </td>
            </tr>
            <tr>
              <td>Mean input tokens / run</td>
              <td className="num">41,279</td>
              <td className="num">7,512</td>
              <td className="num">
                <strong>5.49× reduction</strong>
              </td>
            </tr>
            <tr>
              <td>Mean cost / run</td>
              <td className="num">$0.07006</td>
              <td className="num">$0.02269</td>
              <td className="num">
                <strong>3.09× reduction</strong>
              </td>
            </tr>
            <tr>
              <td>Mean wall latency</td>
              <td className="num">14.36s</td>
              <td className="num">26.93s</td>
              <td className="num">overhead disclosed</td>
            </tr>
          </tbody>
        </table>
      </Timegroup>

      <Timegroup mode="fixed" duration="23.4s" className="scene dark-scene scene-pad">
        <Audio src="/assets/audio/scene6.m4a" />
        <p className="kicker">Evidence hardening</p>
        <h1 className="title-lg">Causal. Governed. Resumable. SQL-visible.</h1>
        <div className="hardening-grid">
          <div className="hardening-card rise-in">
            <p className="hardening-value">12</p>
            <h3>Traced decisions</h3>
            <p>
              Every decision carries retrieval, write, workflow, artifact, and token operations.
            </p>
          </div>
          <div className="hardening-card rise-in delay-1">
            <p className="hardening-value">on/off</p>
            <h3>Memory causality</h3>
            <p>The same fixed Wingman question is compared with and without shared memory.</p>
          </div>
          <div className="hardening-card rise-in delay-2">
            <p className="hardening-value">approved</p>
            <h3>Collective memory</h3>
            <p>Lessons stay private until a person explicitly promotes them into shared memory.</p>
          </div>
          <div className="hardening-card rise-in delay-3">
            <p className="hardening-value">resumed</p>
            <h3>Checkpoint continuity</h3>
            <p>A verified Coach checkpoint lets the Wingman continue in a second process.</p>
          </div>
        </div>
        <div className="boundary-strip rise-in delay-3">
          <span>
            <strong>YSQL exact match</strong> 12 canonical decisions · 0 missing · 0 mismatches
          </span>
          <span>0.37 → 0.6758 retrieval remediation · AMP boundary documented</span>
        </div>
      </Timegroup>

      <Timegroup mode="fixed" duration="11.1s" className="scene dark-scene scene-pad">
        <Audio src="/assets/audio/scene7.m4a" />
        <p className="kicker">Try the evidence</p>
        <Text className="title-xl" split="word" stagger="80ms">
          Run one decision. Test what memory changed.
        </Text>
        <div className="close-url rise-in delay-1">mettle-xi.vercel.app/contextcon</div>
        <p className="disclosure">
          Disclosure: Mettle existed before ContextCon. The new hackathon work is the shared Meko
          context layer, replay and audit surface, YugabyteDB/YSQL audit export, memory ablation,
          checkpoint/resume evidence, human-approved promotion, token instrumentation, benchmark
          harness, self-learning remediation, and documentation.
        </p>
      </Timegroup>
    </Timegroup>
  );
};
