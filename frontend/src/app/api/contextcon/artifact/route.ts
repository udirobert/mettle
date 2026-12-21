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
  if (contextconRateLimited(`artifact:${rateKey(request)}`, 30, 60 * 60 * 1000)) {
    return contextconDegraded('rate limited — artifact hashes remain visible in the trace');
  }
  let body: { content_hash?: string; conversation_id?: string };
  try {
    body = (await request.json()) as { content_hash?: string; conversation_id?: string };
  } catch {
    return contextconDegraded('invalid artifact request');
  }
  if (!/^[a-fA-F0-9]{64}$/.test(body.content_hash || '')) {
    return contextconDegraded('invalid artifact hash');
  }
  try {
    const response = await postContextconAgent('meko/artifact', {
      content_hash: body.content_hash,
      conversation_id: body.conversation_id,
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
