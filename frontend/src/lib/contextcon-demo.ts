const AGENT_URL = (process.env.AGENT_URL || 'http://localhost:8123').replace(/\/$/, '');

export const CONTEXTCON_OWNER = 'c_contextcon_demo';

const buckets = new Map<string, { count: number; resetAt: number }>();

export function contextconRateLimited(key: string, limit: number, windowMs: number): boolean {
  const now = Date.now();
  const bucket = buckets.get(key);
  if (!bucket || bucket.resetAt <= now) {
    buckets.set(key, { count: 1, resetAt: now + windowMs });
    return false;
  }
  bucket.count += 1;
  return bucket.count > limit;
}

export async function postContextconAgent(endpoint: string, body: unknown): Promise<Response> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 45_000);
  try {
    return await fetch(`${AGENT_URL}/${endpoint}`, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'x-mettle-client-id': CONTEXTCON_OWNER,
      },
      body: JSON.stringify(body),
      signal: controller.signal,
      cache: 'no-store',
    });
  } finally {
    clearTimeout(timeout);
  }
}

export function contextconDegraded(reason: string) {
  return Response.json({ degraded: true, reason }, { status: 200 });
}
