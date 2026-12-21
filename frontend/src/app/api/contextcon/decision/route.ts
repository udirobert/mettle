import { NextRequest } from 'next/server';

import {
  contextconDegraded,
  contextconRateLimited,
  postContextconAgent,
} from '@/lib/contextcon-demo';

const DECISION_BODY = {
  scenario_id: 'salary_review',
  open_reactive_query:
    'She says cash cannot move this cycle. What should I ask for instead of conceding?',
  transcript: [
    {
      speaker: 'counterpart',
      text: 'I hear the ask, but cash cannot move this cycle.',
      timestamp: '2026-12-21T15:03:00Z',
    },
  ],
};

function rateKey(request: NextRequest): string {
  return request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'unknown';
}

export async function POST(request: NextRequest) {
  if (contextconRateLimited(`decision:${rateKey(request)}`, 8, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — replay evidence remains available');
  }
  try {
    const response = await postContextconAgent('webmcp/wingman', DECISION_BODY);
    const text = await response.text();
    return new Response(text, {
      status: response.status,
      headers: { 'content-type': 'application/json' },
    });
  } catch {
    return contextconDegraded('agent unreachable');
  }
}
