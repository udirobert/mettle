import { NextRequest } from 'next/server';

import {
  contextconDegraded,
  contextconRateLimited,
  postContextconAgent,
} from '@/lib/contextcon-demo';

const REPLAY_BODY = {
  scenario_id: 'salary_review',
  counterpart_profile: {
    name: 'Dana Whitfield',
    organization: 'Meridian Labs',
  },
  limit: 50,
};

function rateKey(request: NextRequest): string {
  return request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'unknown';
}

export async function POST(request: NextRequest) {
  if (contextconRateLimited(`replay:${rateKey(request)}`, 30, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — static benchmark evidence remains available');
  }
  try {
    const response = await postContextconAgent('meko/replay', REPLAY_BODY);
    const text = await response.text();
    return new Response(text, {
      status: response.status,
      headers: { 'content-type': 'application/json' },
    });
  } catch {
    return contextconDegraded('agent unreachable');
  }
}
