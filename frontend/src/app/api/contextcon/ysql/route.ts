import { contextconYsqlEvidence } from '@/lib/contextcon-ysql-evidence';

export async function GET() {
  return Response.json(contextconYsqlEvidence);
}
