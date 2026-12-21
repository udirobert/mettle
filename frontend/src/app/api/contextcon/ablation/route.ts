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
  if (contextconRateLimited(`ablation:${rateKey(request)}`, 4, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — use the replay/audit evidence instead');
  }
  try {
    const response = await postContextconAgent('meko/memory-ablation', {});
    const text = await response.text();
    return new Response(text, {
      status: response.status,
      headers: { 'content-type': 'application/json' },
    });
  } catch {
    return contextconDegraded('agent unreachable');
  }
}
