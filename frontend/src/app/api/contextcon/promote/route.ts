import { NextRequest } from 'next/server';

import {
  contextconDegraded,
  contextconRateLimited,
  postContextconAgent,
} from '@/lib/contextcon-demo';

function rateKey(request: NextRequest): string {
  return request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'unknown';
}

export async function POST(request: NextRequest) {
  if (contextconRateLimited(`promote:${rateKey(request)}`, 6, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — promotion is deliberately human-gated');
  }
  let body: { memory_id?: string; reviewer?: string };
  try {
    body = await request.json();
  } catch {
    return contextconDegraded('invalid approval request');
  }
  if (!/^[0-9a-fA-F-]{36}$/.test(body.memory_id || '')) {
    return contextconDegraded('a pending memory id is required');
  }
  try {
    const response = await postContextconAgent('meko/promote', {
      memory_id: body.memory_id,
      approved: true,
      reviewer: String(body.reviewer || 'ContextCon judge').slice(0, 80),
      scenario_id: 'salary_review',
      counterpart_profile: {
        name: 'Dana Whitfield',
        organization: 'Meridian Labs',
      },
    });
    const text = await response.text();
    return new Response(text, {
      status: response.status,
      headers: { 'content-type': 'application/json' },
    });
  } catch {
    return contextconDegraded('agent unreachable');
  }
}
