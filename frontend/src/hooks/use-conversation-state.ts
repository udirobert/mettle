'use client';

import { useAgent, useCopilotKit } from '@copilotkit/react-core/v2';
import { findEvent, registerEvent } from '@/fixtures/lp-event';
import { SALARY_EVENT } from '@/fixtures/salary-event';

// Dana is the featured event; register her before any lookup can miss.
registerEvent(SALARY_EVENT);

/**
 * Shared conversation state contract — mirrors backend/graph/state.py.
 *
 * Every phase component reads from and writes to the same agent state object.
 * Do not duplicate this shape in component-local state; call setPartial()
 * to update fields and let CopilotKit sync to the graph.
 */

export type TranscriptTurn = {
  speaker: 'user' | 'counterpart' | 'system';
  text: string;
  timestamp: string;
};

export type Nudge = {
  id: string;
  kind: 'repetition' | 'long_monologue' | 'concession' | 'timing' | 'other';
  message: string;
  timestamp: string;
  source_turn_index: number;
};

export type PerspectiveResult = {
  name: string;
  analysis: string;
};

export type ContextSource = {
  source_id: string;
  provider:
    | 'gmail'
    | 'calendar'
    | 'outlook'
    | 'slack'
    | 'notion'
    | 'drive'
    | 'exa'
    | 'firecrawl'
    | 'tinyfish'
    | 'agentmail'
    | 'solari'
    | 'manual';
  title: string;
  author: string | null;
  timestamp: string | null;
  url: string | null;
  /** Solari recorded browser session that gathered this source (replayable). */
  replay_session_id?: string | null;
};

export type EvidenceClaim = {
  claim: string;
  source_ids: string[];
  confidence: 'low' | 'medium' | 'high';
  relevance:
    | 'stakes'
    | 'counterpart'
    | 'objection'
    | 'commitment'
    | 'number'
    | 'timeline'
    | 'market'
    | 'company'
    | 'person'
    | 'risk';
  /** Where the evidence came from — drives provenance badges in the UI. */
  provenance?: 'inbox' | 'paste' | 'web' | 'memory' | 'stated';
  /** Citation (pinned contract): the verbatim passage the claim rests on. */
  quote?: string;
  /** Citation: where the passage lives (http/https only). */
  source_url?: string;
  /** Citation: ISO-8601 time the source was read. */
  fetched_at?: string;
  /** Council inclusion — approved claims can still be individually withheld. */
  include_in_coach?: boolean;
  decision?: 'pending' | 'approved' | 'rejected';
};

/** A debrief commitment plus the verbatim transcript line backing it.
 * Written by the debrief node; notes without a verbatim match fail closed
 * and never appear here. */
export type DebriefCommitment = {
  text: string;
  quote: string;
  speaker: string;
};

export type ScoutEvent = {
  ts: string;
  actor: 'scout';
  action: string;
  detail: string;
  sources?: string[];
};

export type ContextBrief = {
  status: 'empty' | 'draft' | 'approved' | 'rejected';
  sources: ContextSource[];
  claims: EvidenceClaim[];
  counterpart_history: string[];
  open_commitments: string[];
  sensitive_redactions: string[];
  user_approved_at: string | null;
};

export type CoachAnalysis = {
  blind_spots: string[];
  concrete_moves: string[];
  likely_objections: string[];
  opening_strategy: string;
  /** "If she says X → you say Y." Absent on briefs saved before this shipped. */
  if_then?: Array<{ trigger: string; response: string }>;
  perspectives: PerspectiveResult[];
  disagreements: string[];
  consensus: string[];
};

export type NudgeAcknowledgement = {
  nudge_id: string;
  resolution: 'acted' | 'skipped';
  at: string;
};

export type ConversationState = {
  scenario_id: string;
  stakes: string;
  counterpart_profile: Record<string, unknown>;
  user_weak_points: string[];
  transcript: TranscriptTurn[];
  nudges_sent: Nudge[];
  open_reactive_query: string | null;
  awaiting_reactive_query?: boolean;
  phase: 'prep' | 'rehearsal' | 'live' | 'debrief';
  reactive_reply?: string | null;
  debrief_notes?: string[];
  debrief_commitments?: DebriefCommitment[];
  coach_analysis?: CoachAnalysis;
  coach_stage?: 'idle' | 'debating' | 'perspectives' | 'ready';
  context_brief?: ContextBrief;
  /** Auditable log of pre-arrival Scout agent work, rendered in the UI. */
  scout_log?: ScoutEvent[];
  /** The agent's own AgentMail address — the front door for forwarded threads. */
  agent_inbox_address?: string;
  /** Pointer into Neon counterpart memory for repeat counterparts. */
  counterpart_history_ref?: string;
  reactive_query_prefill?: string | null;
  nudge_acknowledgements?: NudgeAcknowledgement[];
  privacy_mode?: 'private' | 'shared';
  /** How the conversation being debriefed actually happened: last-writer-wins. */
  conversation_source?: 'rehearsal' | 'live';
  /** Hash-only anonymous owner identity shared with the backend memory layer. */
  client_id?: string;
  /** Latest bounded Meko recall, mirrored from backend/graph/state.py. */
  meko_snapshot?: MekoContextSnapshot;
  /** Compact shared-memory audit trail shown in the explainability surface. */
  meko_events?: MekoContextEvent[];
};

export type MekoCitation = {
  kind: 'memory' | 'knowledge_base' | 'conversation';
  id: string;
  text: string;
  score?: number;
  distance?: number;
  match_type?: string;
  conversation_id?: string;
};

export type MekoContextSnapshot = {
  status: 'disabled' | 'unavailable' | 'ready';
  query: string;
  memories: MekoCitation[];
  knowledge: MekoCitation[];
  conversation_hits: MekoCitation[];
  captured_at: string;
  reason?: string;
  error?: string;
  token_savings?: { tokens_saved?: number } | null;
  datapack_id?: string;
  conversation_id?: string;
};

export type MekoContextEvent = {
  ts: string;
  agent: string;
  action: string;
  detail: string;
  citations: MekoCitation[];
  artifact_hash?: string;
  artifact_confirmed?: boolean;
  conversation_id?: string;
};

export type MekoReplayTurn = {
  ts: string;
  agent: string;
  agent_id: string;
  conversation_id: string;
  message_id: string;
  scenario_id?: string;
  input: string;
  output: string;
  reasoning: string;
  plan: string[];
  citation_ids: string[];
  artifact_hash?: string | null;
  memory_ids: string[];
};

export type MekoReplay = {
  status: 'disabled' | 'unavailable' | 'ready';
  reason?: string;
  error?: string;
  datapack_id?: string;
  owner_id?: string;
  scenario_id?: string;
  counterpart_key?: string;
  agents?: string[];
  conversation_count?: number;
  turn_count?: number;
  turns: MekoReplayTurn[];
};

export type MekoArtifact = {
  artifact_id?: string;
  content_hash: string;
  filename?: string;
  content_type?: string;
  size_bytes?: number;
  verified: boolean;
  text: string;
};

export type ConversationStateUpdate = Partial<ConversationState>;

export function useConversationState() {
  const { agent } = useAgent();
  const { copilotkit } = useCopilotKit();
  const state = (agent.state ?? {}) as ConversationState;

  const setPartial = (update: ConversationStateUpdate) => {
    // AG-UI state updates replace the full object. Preserve fields owned by
    // other phases when applying a partial UI update.
    agent.setState({ ...(agent.state ?? {}), ...update });
  };

  /**
   * Ensure graph runs carry the same hash-only owner identity as the backend
   * memory routes. The raw cookie remains HttpOnly; /api/client-id exposes only
   * its derived hash to this browser.
   */
  const ensureClientId = async (): Promise<string | undefined> => {
    const existing = (agent.state as ConversationState | undefined)?.client_id;
    if (existing) return existing;
    try {
      const response = await fetch('/api/client-id', { cache: 'no-store' });
      if (!response.ok) return undefined;
      const data = (await response.json()) as { client_id?: string };
      if (!data.client_id) return undefined;
      agent.setState({ ...(agent.state ?? {}), client_id: data.client_id });
      await copilotkit.waitForPendingFrameworkUpdates();
      return data.client_id;
    } catch {
      return undefined;
    }
  };

  const setPhase = (phase: ConversationState['phase']) => {
    setPartial({ phase });
  };

  const setScenarioId = (scenarioId: string) => {
    setPartial({ scenario_id: scenarioId });
  };

  const appendTranscriptTurn = (turn: TranscriptTurn) => {
    setPartial({ transcript: [...(state.transcript ?? []), turn] });
  };

  const runLiveTurn = async (speaker: TranscriptTurn['speaker'], text: string) => {
    const cleanText = text.trim();
    if (!cleanText || agent.isRunning) return;
    await ensureClientId();

    const transcript = [
      ...(state.transcript ?? []),
      {
        speaker,
        text: cleanText,
        timestamp: new Date().toISOString(),
      },
    ];

    setPartial({
      phase: 'live',
      transcript,
      awaiting_reactive_query: false,
      conversation_source: 'live',
    });
    await copilotkit.waitForPendingFrameworkUpdates();
    agent.addMessage({
      id: crypto.randomUUID(),
      role: 'user',
      content: 'Evaluate the latest finalized live transcript turn.',
    });
    await copilotkit.runAgent({ agent });
  };

  const startReactiveSession = async (prefillQuery?: string) => {
    if (agent.isRunning) return;
    await ensureClientId();

    setPartial({
      phase: 'live',
      awaiting_reactive_query: true,
      open_reactive_query: null,
      reactive_query_prefill: prefillQuery ?? null,
    });
    await copilotkit.waitForPendingFrameworkUpdates();
    agent.addMessage({
      id: crypto.randomUUID(),
      role: 'user',
      content: 'Open a quick-answer prompt for the live conversation.',
    });
    await copilotkit.runAgent({ agent });
  };

  const runOpponentTurn = async (text: string) => {
    const cleanText = text.trim();
    if (!cleanText || agent.isRunning) return;
    await ensureClientId();

    const transcript = [
      ...(state.transcript ?? []),
      {
        speaker: 'user' as const,
        text: cleanText,
        timestamp: new Date().toISOString(),
      },
    ];

    setPartial({
      phase: 'rehearsal',
      transcript,
      conversation_source: 'rehearsal',
    });
    await copilotkit.waitForPendingFrameworkUpdates();
    agent.addMessage({
      id: crypto.randomUUID(),
      role: 'user',
      content: 'Respond to the latest rehearsal turn as the counterpart.',
    });
    await copilotkit.runAgent({ agent });
  };

  const runDebrief = async () => {
    if (agent.isRunning) return;
    await ensureClientId();

    setPartial({ phase: 'debrief' });
    await copilotkit.waitForPendingFrameworkUpdates();
    const source = state.conversation_source === 'rehearsal' ? 'rehearsal' : 'live';
    agent.addMessage({
      id: crypto.randomUUID(),
      role: 'user',
      content: `Produce a post-conversation debrief from the transcript. This conversation was a ${source === 'rehearsal' ? 'REHEARSAL against the simulated counterpart' : 'LIVE conversation transcribed in real time'} — calibrate commitment language accordingly.`,
    });
    await copilotkit.runAgent({ agent });
  };

  const openEvent = (scenarioId: string) => {
    const event = findEvent(scenarioId);
    if (!event) return;

    setPartial({
      scenario_id: event.id,
      phase: 'prep',
      stakes: event.stakes,
      counterpart_profile: event.counterpartProfile,
      user_weak_points: event.userWeakPoints,
      coach_analysis: undefined,
      coach_stage: 'idle',
      context_brief: undefined,
      transcript: [],
      nudges_sent: [],
      nudge_acknowledgements: [],
      reactive_reply: null,
      debrief_notes: [],
      conversation_source: undefined,
      meko_snapshot: undefined,
      meko_events: [],
    });
  };

  const acknowledgeNudge = (nudgeId: string, resolution: 'acted' | 'skipped') => {
    const acknowledgements = state.nudge_acknowledgements ?? [];
    if (acknowledgements.some((ack) => ack.nudge_id === nudgeId)) return;
    setPartial({
      nudge_acknowledgements: [
        ...acknowledgements,
        { nudge_id: nudgeId, resolution, at: new Date().toISOString() },
      ],
    });
  };

  const setPrivacyMode = (mode: 'private' | 'shared') => {
    setPartial({ privacy_mode: mode });
  };

  const runCoach = async (
    scenarioId: string,
    options?: { contextBrief?: ContextBrief },
  ) => {
    if (agent.isRunning) return;
    await ensureClientId();

    setPartial({
      scenario_id: scenarioId,
      phase: 'prep',
      coach_analysis: undefined,
      coach_stage: 'debating',
      ...(options?.contextBrief ? { context_brief: options.contextBrief } : {}),
    });
    await copilotkit.waitForPendingFrameworkUpdates();
    agent.addMessage({
      id: crypto.randomUUID(),
      role: 'user',
      content:
        'Prepare this conversation: load the scenario and run the Coach council debate.',
    });
    await copilotkit.runAgent({ agent });
  };

  return {
    state,
    setPartial,
    setPhase,
    setScenarioId,
    appendTranscriptTurn,
    runCoach,
    openEvent,
    runLiveTurn,
    runOpponentTurn,
    runDebrief,
    startReactiveSession,
    acknowledgeNudge,
    setPrivacyMode,
    isAgentRunning: agent.isRunning,
  };
}
