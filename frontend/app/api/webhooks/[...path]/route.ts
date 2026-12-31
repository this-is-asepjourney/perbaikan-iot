import { NextRequest } from "next/server";
import { proxyToBackend } from "@/lib/proxy";

export const dynamic = "force-dynamic";

type RouteContext = { params: { path: string[] } };

async function handle(req: NextRequest, context: RouteContext) {
  const joined = (context.params?.path ?? []).join("/");
  return proxyToBackend(req, `/api/webhooks/${joined}`);
}

export const POST = handle;
export const GET = handle;
