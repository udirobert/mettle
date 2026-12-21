'use client';

import { useState } from 'react';
import { Brain, Check, Hash, RotateCcw } from 'lucide-react';

import type {
  MekoContextEvent,
  MekoContextSnapshot,
  MekoArtifact,
  MekoReplay,
} from '@/hooks/use-conversation-state';

import styles from './meko-context-panel.module.css';

function shortHash(hash: string): string {
  return hash.length > 14 ? `${hash.slice(0, 8)}…${hash.slice(-4)}` : hash;
}

function countRecalled(snapshot?: MekoContextSnapshot): number {
  if (!snapshot) return 0;
  return (
    (snapshot.memories?.length ?? 0) +
    (snapshot.knowledge?.length ?? 0) +
    (snapshot.conversation_hits?.length ?? 0)
  );
}

function agentLabel(agent: string): string {
  return agent.charAt(0).toUpperCase() + agent.slice(1);
}

/**
 * Judge-readable shared-memory evidence. This is intentionally not a raw trace
 * viewer: it explains which prior context influenced the current advice, what
 * was written, and which artifacts were hash-verified in language a non-technical
 * reviewer can follow.
 */
export function MekoContextPanel({
  snapshot,
  events,
  replayRequest,
}: {
  snapshot?: MekoContextSnapshot;
  events?: MekoContextEvent[];
  replayRequest?: {
    scenario_id?: string;
    counterpart_profile?: Record<string, unknown>;
  };
}) {
  const [replay, setReplay] = useState<MekoReplay | null>(null);
  const [replayOpen, setReplayOpen] = useState(false);
  const [replayLoading, setReplayLoading] = useState(false);
  const [replayError, setReplayError] = useState<string | null>(null);
  const [artifact, setArtifact] = useState<MekoArtifact | null>(null);
  const [artifactOpen, setArtifactOpen] = useState(false);
  const [artifactLoading, setArtifactLoading] = useState(false);
  const [artifactError, setArtifactError] = useState<string | null>(null);

  const trail = events ?? [];
  const counterpartName = replayRequest?.counterpart_profile?.name;
  const canReplay = typeof counterpartName === 'string' && counterpartName.trim().length > 0;

  const loadReplay = async () => {
    if (replay) {
      setReplayOpen((open) => !open);
      return;
    }
    setReplayLoading(true);
    setReplayError(null);
    try {
      const response = await fetch('/api/agent/meko/replay', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scenario_id: replayRequest?.scenario_id || 'conversation',
          counterpart_profile: replayRequest?.counterpart_profile || {},
          limit: 20,
        }),
      });
      if (!response.ok) throw new Error('replay unavailable');
      const data = (await response.json()) as MekoReplay;
      setReplay(data);
      setReplayOpen(true);
    } catch {
      setReplayError(
        'Replay is temporarily unavailable; the local decision trail above is still intact.',
      );
    } finally {
      setReplayLoading(false);
    }
  };

  const loadArtifact = async (hash: string, conversationId?: string) => {
    if (artifact?.content_hash === hash) {
      setArtifactOpen((open) => !open);
      return;
    }
    setArtifactLoading(true);
    setArtifactError(null);
    try {
      const response = await fetch('/api/agent/meko/artifact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content_hash: hash,
          conversation_id: conversationId,
          scenario_id: replayRequest?.scenario_id || 'conversation',
          counterpart_profile: replayRequest?.counterpart_profile || {},
        }),
      });
      if (!response.ok) throw new Error('artifact unavailable');
      const data = (await response.json()) as { found?: boolean; artifact?: MekoArtifact };
      if (!data.found || !data.artifact) throw new Error('artifact unavailable');
      setArtifact(data.artifact);
      setArtifactOpen(true);
    } catch {
      setArtifactError(
        'Artifact readback is temporarily unavailable; its hash is still shown above.',
      );
    } finally {
      setArtifactLoading(false);
    }
  };

  if (!snapshot && trail.length === 0) return null;

  const recalled = countRecalled(snapshot);
  const agents = Array.from(new Set(trail.map((event) => event.agent)));
  const latest = trail.at(-1);
  const citations = latest?.citations?.slice(0, 3) ?? [];
  const saved = snapshot?.token_savings?.tokens_saved;
  const artifacts = trail.filter((event) => event.artifact_hash);
  const latestArtifact = [...artifacts].reverse().find((event) => event.artifact_hash);
  const visibleTrail = trail.slice(-6).reverse();
  const visibleReplayTurns = replay?.turns?.slice(-5) ?? [];

  return (
    <section className={styles.panel} aria-label="How shared memory shaped this advice">
      <div className={styles.head}>
        <h3 className={styles.title}>
          <Brain size={12} aria-hidden="true" /> Shared memory — show your work
        </h3>
        <span className={styles.count}>
          {agents.length || 1} agent{agents.length === 1 ? '' : 's'} · {trail.length} traced
          decision
          {trail.length === 1 ? '' : 's'}
        </span>
      </div>

      {snapshot?.status === 'ready' ? (
        <div className={styles.explanation}>
          <p className={styles.groupLabel}>Explain this decision</p>
          <p className={styles.note}>
            Mettle did not replay the whole history. It retrieved {recalled} bounded item
            {recalled === 1 ? '' : 's'} that matched this counterpart and decision, then used them
            as context — while approved evidence and the current transcript still win if they
            conflict.
          </p>
          {latest && (
            <p className={styles.latest}>
              Latest: <strong>{agentLabel(latest.agent)}</strong> — {latest.detail}
            </p>
          )}
          {citations.length > 0 && (
            <ul
              className={styles.citations}
              aria-label="Shared context that influenced the latest decision"
            >
              {citations.map((citation, index) => (
                <li key={`${citation.id}-${index}`}>
                  <span>{citation.kind.replace('_', ' ')}</span>
                  {citation.text}
                </li>
              ))}
            </ul>
          )}
          {typeof saved === 'number' && saved > 0 && (
            <p className={styles.saving}>
              Meko estimates {saved.toLocaleString()} tokens of prior context were not replayed for
              this retrieval.
            </p>
          )}
        </div>
      ) : (
        <p className={styles.note}>
          Shared memory is {snapshot?.status === 'unavailable' ? 'temporarily unavailable' : 'off'};
          Mettle is using only the local conversation state.
        </p>
      )}

      {visibleTrail.length > 0 && (
        <div>
          <p className={styles.groupLabel}>Decision trail</p>
          <ol className={styles.trail}>
            {visibleTrail.map((event, index) => (
              <li key={`${event.ts}-${index}`} className={styles.event}>
                <div className={styles.eventTop}>
                  <strong>{agentLabel(event.agent)}</strong>
                  <span>{event.action}</span>
                </div>
                <p>{event.detail}</p>
                <div className={styles.evidenceRow}>
                  {(event.citations?.length ?? 0) > 0 && (
                    <span>
                      <Check size={11} aria-hidden="true" /> {event.citations.length} citation
                      {event.citations.length === 1 ? '' : 's'}
                    </span>
                  )}
                  {event.artifact_hash && (
                    <span title={event.artifact_hash}>
                      <Hash size={11} aria-hidden="true" /> artifact{' '}
                      {shortHash(event.artifact_hash)}
                      {event.artifact_confirmed ? ' verified' : ''}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      {latestArtifact?.artifact_hash && (
        <div className={styles.replayBlock}>
          <button
            type="button"
            className={styles.replayButton}
            onClick={() =>
              loadArtifact(latestArtifact.artifact_hash!, latestArtifact.conversation_id)
            }
            disabled={artifactLoading}
            aria-expanded={artifactOpen}
          >
            <Hash size={12} aria-hidden="true" />
            {artifactLoading
              ? 'Verifying artifact…'
              : artifactOpen
                ? 'Hide verified artifact'
                : 'Read verified artifact'}
          </button>
          {artifactError && <p className={styles.replayError}>{artifactError}</p>}
          {artifactOpen && artifact && (
            <div className={styles.artifactView}>
              <div className={styles.eventTop}>
                <strong>{artifact.filename || 'Meko artifact'}</strong>
                <span>{artifact.verified ? 'sha256 verified' : 'hash mismatch'}</span>
              </div>
              <pre>{artifact.text}</pre>
            </div>
          )}
        </div>
      )}

      {canReplay && (
        <div className={styles.replayBlock}>
          <button
            type="button"
            className={styles.replayButton}
            onClick={loadReplay}
            disabled={replayLoading}
            aria-expanded={replayOpen}
          >
            <RotateCcw size={12} aria-hidden="true" />
            {replayLoading
              ? 'Reconstructing trace…'
              : replay
                ? replayOpen
                  ? 'Hide traced decisions'
                  : 'Replay traced decisions'
                : 'Replay traced decisions'}
          </button>
          {replayError && <p className={styles.replayError}>{replayError}</p>}
          {replayOpen && replay && (
            <div className={styles.replay}>
              {replay.status === 'ready' && visibleReplayTurns.length > 0 ? (
                <>
                  <p className={styles.note}>
                    Replayed from Meko&apos;s stored conversations: input, reasoning, and outcome
                    stay attached as work passes between agents. Showing the latest{' '}
                    {visibleReplayTurns.length} of {replay.turn_count ?? visibleReplayTurns.length}{' '}
                    traced turn
                    {(replay.turn_count ?? visibleReplayTurns.length) === 1 ? '' : 's'} in
                    chronological order.
                  </p>
                  <ol className={styles.replayTurns}>
                    {visibleReplayTurns.map((turn, index) => (
                      <li key={`${turn.message_id}-${index}`}>
                        <div className={styles.eventTop}>
                          <strong>{agentLabel(turn.agent)}</strong>
                          <span>{turn.ts.replace('T', ' ').slice(0, 19)}</span>
                        </div>
                        <p>
                          <b>Heard:</b> {turn.input}
                        </p>
                        <p>
                          <b>Why:</b> {turn.reasoning}
                        </p>
                        <p>
                          <b>Did:</b> {turn.output}
                        </p>
                        {(turn.citation_ids.length > 0 ||
                          turn.memory_ids.length > 0 ||
                          turn.artifact_hash) && (
                          <div className={styles.evidenceRow}>
                            {turn.citation_ids.length > 0 && (
                              <span>{turn.citation_ids.length} recalled citation(s)</span>
                            )}
                            {turn.memory_ids.length > 0 && (
                              <span>{turn.memory_ids.length} memory write(s)</span>
                            )}
                            {turn.artifact_hash && (
                              <span>artifact {shortHash(turn.artifact_hash)}</span>
                            )}
                          </div>
                        )}
                      </li>
                    ))}
                  </ol>
                </>
              ) : (
                <p className={styles.note}>
                  {replay.status === 'ready'
                    ? 'No replayable traced turns are stored for this counterpart yet.'
                    : `Replay is ${replay.status === 'disabled' ? 'off' : 'unavailable'}: ${replay.reason || replay.error || 'shared memory is not ready'}.`}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      <p className={styles.caveat}>
        Boundary: remembered context is a lead, not proof. Quote-backed commitments, user-approved
        evidence, and the live transcript outrank it. Scout traces triage without storing the raw
        thread in shared memory.
        {artifacts.length > 0 &&
          ` ${artifacts.length} artifact${artifacts.length === 1 ? '' : 's'} carry content hashes for verification.`}
      </p>
    </section>
  );
}
