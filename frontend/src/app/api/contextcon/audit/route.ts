import { NextRequest } from 'next/server';

import {
  contextconDegraded,
  contextconRateLimited,
  postContextconAgent,
} from '@/lib/contextcon-demo';

const AUDIT_BODY = {
  scenario_id: 'salary_review',
  counterpart_profile: {
    name: 'Dana Whitfield',
    organization: 'Meridian Labs',
  },
  limit: 30,
};

function rateKey(request: NextRequest): string {
  return request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'unknown';
}

export async function POST(request: NextRequest) {
  if (contextconRateLimited(`audit:${rateKey(request)}`, 8, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — existing audit artifacts remain available');
  }
  try {
    const response = await postContextconAgent('meko/audit', AUDIT_BODY);
    const text = await response.text();
    return new Response(text, {
      status: response.status,
      headers: { 'content-type': 'application/json' },
    });
  } catch {
    return contextconDegraded('agent unreachable');
  }
}
