import { NextRequest, NextResponse } from 'next/server';

import { hashClientIdentifier } from '@/lib/telemetry';

/**
 * Return only the hash of the anonymous HttpOnly session cookie. Browser code
 * needs the same owner identity that the backend memory routes receive, but it
 * must never need access to the raw session cookie itself.
 */
export async function GET(request: NextRequest) {
  const sid = request.cookies.get('mettle_sid')?.value;
  if (!sid) {
    return NextResponse.json({ error: 'No anonymous session' }, { status: 401 });
  }
  return NextResponse.json(
    { client_id: hashClientIdentifier(sid) },
    { headers: { 'Cache-Control': 'no-store' } },
  );
}
