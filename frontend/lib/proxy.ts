import { NextRequest, NextResponse } from "next/server";

const FORWARD_REQUEST_HEADERS = [
  "authorization",
  "content-type",
  "accept",
  "x-webhook-secret",
  "x-aaron-key",
];

const FORWARD_RESPONSE_HEADERS = [
  "content-type",
  "content-disposition",
  "x-content-type-options",
  "cache-control",
];

function getBackendBaseUrl(): string {
  return (process.env.BACKEND_INTERNAL_URL || "http://localhost:8106").replace(/\/+$/, "");
}

export async function proxyToBackend(req: NextRequest, backendPath: string): Promise<NextResponse> {
  const baseUrl = getBackendBaseUrl();
  const normalizedPath = backendPath.startsWith("/") ? backendPath : `/${backendPath}`;
  const targetUrl = `${baseUrl}${normalizedPath}${req.nextUrl.search}`;

  const headers = new Headers();
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = req.headers.get(name);
    if (value) {
      headers.set(name, value);
    }
  }

  const init: RequestInit = {
    method: req.method,
    headers,
    cache: "no-store",
    redirect: "manual",
  };

  if (req.method !== "GET" && req.method !== "HEAD" && req.method !== "OPTIONS") {
    const body = await req.arrayBuffer();
    if (body.byteLength > 0) {
      init.body = body;
    }
  }

  let upstream: Response;
  try {
    upstream = await fetch(targetUrl, init);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.error(`[api-proxy] Failed to reach backend at ${targetUrl}: ${message}`);
    return NextResponse.json(
      {
        detail: `Backend API unreachable at ${baseUrl}. Check BACKEND_INTERNAL_URL and backend container health.`,
      },
      { status: 502 }
    );
  }

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) {
      responseHeaders.set(name, value);
    }
  }

  const responseBody = await upstream.arrayBuffer();
  return new NextResponse(responseBody, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}
