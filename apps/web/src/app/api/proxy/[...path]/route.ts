import { SignJWT } from 'jose';
import { getToken } from 'next-auth/jwt';
import { NextRequest, NextResponse } from 'next/server';

const MUTATING_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);
const HEALTH_PATHS = new Set([
  '/health',
  '/healthz',
  '/readyz',
  '/version',
  '/metrics',
  '/health/live',
  '/health/ready',
]);
const PROXY_JWT_TTL_SECONDS = 300;
const NULL_BODY_STATUSES = new Set([204, 205, 304]);

type RouteContext = { params: Promise<{ path: string[] }> };

function isReadOnlyDemo(): boolean {
  const raw = (process.env.ASTRAEUS_READ_ONLY_DEMO ?? '').trim().toLowerCase();
  return raw === 'true' || raw === '1' || raw === 'yes' || raw === 'on';
}

function problemResponse(
  status: number,
  title: string,
  detail: string,
  code: string,
  instance: string,
): NextResponse {
  return new NextResponse(
    JSON.stringify({
      type: `https://astraeus.dev/errors/${code}`,
      title,
      status,
      detail,
      code,
      instance,
    }),
    {
      status,
      headers: { 'content-type': 'application/problem+json' },
    },
  );
}

/**
 * BFF proxy — validates sessions, enforces READ_ONLY_DEMO, and forwards
 * requests to FastAPI with short-lived HS256 JWTs.
 */
export async function GET(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

export async function HEAD(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

export async function POST(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

export async function PUT(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

export async function PATCH(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

export async function DELETE(request: NextRequest, { params }: RouteContext) {
  const { path } = await params;
  return proxyRequest(request, path);
}

async function signBackendJwt(claims: {
  sub: string;
  role: string;
  name?: string;
}): Promise<string> {
  const signingSecret =
    process.env.ASTRAEUS_AUTH_JWT_SECRET || process.env.NEXTAUTH_SECRET;
  if (!signingSecret) {
    throw new Error('JWT signing secret is not configured');
  }

  const issuer = process.env.ASTRAEUS_AUTH_JWT_ISSUER || 'astraeus';
  const audience = process.env.ASTRAEUS_AUTH_JWT_AUDIENCE || 'astraeus-api';
  const now = Math.floor(Date.now() / 1000);
  const secretBytes = new TextEncoder().encode(signingSecret);

  return new SignJWT({
    sub: claims.sub,
    role: claims.role,
    ...(claims.name ? { name: claims.name } : {}),
    type: 'access',
  })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuer(issuer)
    .setAudience(audience)
    .setIssuedAt(now)
    .setExpirationTime(now + PROXY_JWT_TTL_SECONDS)
    .sign(secretBytes);
}

async function proxyRequest(request: NextRequest, pathSegments: string[]) {
  if (
    pathSegments.length === 0 ||
    pathSegments.some((segment) => segment === '.' || segment === '..')
  ) {
    return problemResponse(
      400,
      'Bad Request',
      'Invalid proxy target path.',
      'astraeus.bff.invalid_path',
      request.nextUrl.pathname,
    );
  }

  const method = request.method.toUpperCase();
  const targetPath = '/' + pathSegments.map(encodeURIComponent).join('/');
  const readOnlyDemo = isReadOnlyDemo();

  if (
    readOnlyDemo &&
    MUTATING_METHODS.has(method) &&
    !HEALTH_PATHS.has(targetPath)
  ) {
    return problemResponse(
      403,
      'Forbidden',
      'Mutations are disabled in read-only demo mode.',
      'astraeus.api.read_only_demo',
      targetPath,
    );
  }

  const token = await getToken({
    req: request,
    secret: process.env.NEXTAUTH_SECRET,
  });

  const isAnonDemoRead =
    !token && readOnlyDemo && (method === 'GET' || method === 'HEAD');

  if (!token && !isAnonDemoRead) {
    return NextResponse.json(
      { error: 'Unauthorized', detail: 'Valid session required' },
      { status: 401 },
    );
  }

  const headers: Record<string, string> = {
    'X-Request-Source': 'web-bff',
  };

  const incomingRequestId = request.headers.get('x-request-id');
  if (incomingRequestId) {
    headers['X-Request-Id'] = incomingRequestId;
  }

  const acceptHeader = request.headers.get('accept');
  if (acceptHeader) {
    headers['Accept'] = acceptHeader;
  }

  if (token) {
    const sub =
      (typeof token.sub === 'string' && token.sub) ||
      (typeof token.name === 'string' && token.name) ||
      'unknown';
    const role =
      (typeof token.role === 'string' && token.role) || 'operator';
    const name = typeof token.name === 'string' ? token.name : undefined;

    let signedJwt: string;
    try {
      signedJwt = await signBackendJwt({ sub, role, name });
    } catch (error) {
      return NextResponse.json(
        { error: 'Configuration error', detail: String(error) },
        { status: 500 },
      );
    }

    headers['Authorization'] = `Bearer ${signedJwt}`;
    headers['X-User-Subject'] = sub;
    headers['X-User-Role'] = role;
  }

  const apiBase = (process.env.API_URL || 'http://localhost:8000').replace(
    /\/+$/,
    '',
  );
  const url = `${apiBase}${targetPath}${request.nextUrl.search}`;

  const fetchOptions: RequestInit = {
    method,
    headers,
  };

  if (method !== 'GET' && method !== 'HEAD') {
    headers['Content-Type'] =
      request.headers.get('content-type') || 'application/json';
    const bodyText = await request.text();
    if (bodyText.length > 0) {
      fetchOptions.body = bodyText;
    }
  }

  try {
    const response = await fetch(url, fetchOptions);
    const responseHeaders = new Headers();

    const upstreamContentType = response.headers.get('content-type');
    if (upstreamContentType) {
      responseHeaders.set('content-type', upstreamContentType);
    }

    const upstreamRequestId = response.headers.get('x-request-id');
    if (upstreamRequestId) {
      responseHeaders.set('x-request-id', upstreamRequestId);
    }

    if (method === 'HEAD' || NULL_BODY_STATUSES.has(response.status)) {
      return new NextResponse(null, {
        status: response.status,
        headers: responseHeaders,
      });
    }

    const bodyBuffer = await response.arrayBuffer();
    return new NextResponse(bodyBuffer, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
    return NextResponse.json(
      { error: 'Backend unavailable', detail: String(error) },
      { status: 502 },
    );
  }
}
