// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { jwtVerify } from 'jose';
import { NextRequest } from 'next/server';

const mockGetToken = vi.fn();

vi.mock('next-auth/jwt', () => ({
  getToken: (...args: unknown[]) => mockGetToken(...args),
}));

import { DELETE, GET, HEAD, PATCH, POST, PUT } from './route';
import { middleware } from '@/middleware';

function makeRequest(
  path: string,
  method = 'GET',
  body?: string,
  headers?: Record<string, string>,
): NextRequest {
  return new NextRequest(`http://localhost:3000${path}`, {
    method,
    headers,
    ...(body !== undefined ? { body } : {}),
  });
}

function makeParams(segments: string[]) {
  return { params: Promise.resolve({ path: segments }) };
}

describe('BFF /api/proxy/[...path]', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    vi.clearAllMocks();
    process.env = {
      ...originalEnv,
      API_URL: 'http://backend.test:8000',
      NEXTAUTH_SECRET: 'test-shared-secret-at-least-32-chars!',
      ASTRAEUS_AUTH_JWT_SECRET: 'test-shared-secret-at-least-32-chars!',
      ASTRAEUS_READ_ONLY_DEMO: 'false',
    };
  });

  afterEach(() => {
    process.env = { ...originalEnv };
    vi.unstubAllGlobals();
  });

  it('rejects unauthenticated requests with 401 JSON when READ_ONLY_DEMO=false', async () => {
    mockGetToken.mockResolvedValue(null);
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    const res = await GET(
      makeRequest('/api/proxy/md/bars?symbol=AAPL'),
      makeParams(['md', 'bars']),
    );

    expect(res.status).toBe(401);
    expect(res.headers.get('location')).toBeNull();
    expect(await res.json()).toEqual({
      error: 'Unauthorized',
      detail: 'Valid session required',
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('forwards anonymous GET and HEAD without Authorization header when READ_ONLY_DEMO=true', async () => {
    process.env.ASTRAEUS_READ_ONLY_DEMO = 'true';
    mockGetToken.mockResolvedValue(null);
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([{ symbol: 'AAPL' }]), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const getRes = await GET(
      makeRequest('/api/proxy/md/bars?symbol=AAPL'),
      makeParams(['md', 'bars']),
    );
    expect(getRes.status).toBe(200);
    expect(await getRes.json()).toEqual([{ symbol: 'AAPL' }]);

    const [getUrl, getInit] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(getUrl).toBe('http://backend.test:8000/md/bars?symbol=AAPL');
    const getHeaders = getInit.headers as Record<string, string>;
    expect(getHeaders['Authorization']).toBeUndefined();
    expect(getHeaders['X-Request-Source']).toBe('web-bff');

    const headRes = await HEAD(
      makeRequest('/api/proxy/readyz', 'HEAD'),
      makeParams(['readyz']),
    );
    expect(headRes.status).toBe(200);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('blocks mutating methods with 403 application/problem+json when READ_ONLY_DEMO=true', async () => {
    process.env.ASTRAEUS_READ_ONLY_DEMO = 'true';
    mockGetToken.mockResolvedValue({ sub: '1', name: 'Operator', role: 'operator' });
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    for (const [handler, method] of [
      [POST, 'POST'],
      [PUT, 'PUT'],
      [PATCH, 'PATCH'],
      [DELETE, 'DELETE'],
    ] as const) {
      const res = await handler(
        makeRequest('/api/proxy/md/backfill', method, JSON.stringify({ symbols: ['AAPL'] })),
        makeParams(['md', 'backfill']),
      );
      expect(res.status).toBe(403);
      expect(res.headers.get('content-type')).toBe('application/problem+json');
      const body = await res.json();
      expect(body.code).toBe('astraeus.api.read_only_demo');
      expect(body.status).toBe(403);
      expect(body.instance).toBe('/md/backfill');
    }

    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('attaches a short-lived HS256 JWT with iss, aud, and exp - iat <= 300 for authenticated users', async () => {
    mockGetToken.mockResolvedValue({
      sub: '1',
      name: 'Operator',
      role: 'operator',
    });

    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const res = await POST(
      makeRequest('/api/proxy/md/bars', 'POST', JSON.stringify({ symbol: 'AAPL' })),
      makeParams(['md', 'bars']),
    );
    expect(res.status).toBe(200);

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Record<string, string>;
    expect(headers['Authorization']).toMatch(/^Bearer /);

    const jwt = headers['Authorization'].slice('Bearer '.length);
    const secret = new TextEncoder().encode('test-shared-secret-at-least-32-chars!');
    const { payload, protectedHeader } = await jwtVerify(jwt, secret, {
      issuer: 'astraeus',
      audience: 'astraeus-api',
      algorithms: ['HS256'],
    });

    expect(protectedHeader.alg).toBe('HS256');
    expect(payload.sub).toBe('1');
    expect(payload.role).toBe('operator');
    expect(payload.type).toBe('access');
    expect(payload.iss).toBe('astraeus');
    expect(payload.aud).toBe('astraeus-api');
    expect(typeof payload.iat).toBe('number');
    expect(typeof payload.exp).toBe('number');
    expect((payload.exp as number) - (payload.iat as number)).toBeLessThanOrEqual(300);
    expect((payload.exp as number) - (payload.iat as number)).toBeGreaterThan(0);
  });

  it('returns 500 when JWT signing secret is missing for authenticated session', async () => {
    delete process.env.ASTRAEUS_AUTH_JWT_SECRET;
    delete process.env.NEXTAUTH_SECRET;
    mockGetToken.mockResolvedValue({ sub: '1', role: 'operator' });
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    const res = await GET(
      makeRequest('/api/proxy/md/runs'),
      makeParams(['md', 'runs']),
    );
    expect(res.status).toBe(500);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('preserves application/problem+json and non-JSON upstream responses without crashing', async () => {
    mockGetToken.mockResolvedValue({ sub: '1', role: 'operator' });

    const problemBody = {
      type: 'https://astraeus.dev/errors/astraeus.md.run_not_found',
      title: 'Not Found',
      status: 404,
      detail: 'Run missing',
      code: 'astraeus.md.run_not_found',
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(problemBody), {
          status: 404,
          headers: { 'content-type': 'application/problem+json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response('upstream plain text error', {
          status: 500,
          headers: { 'content-type': 'text/plain' },
        }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);

    const problemRes = await GET(
      makeRequest('/api/proxy/md/runs/missing'),
      makeParams(['md', 'runs', 'missing']),
    );
    expect(problemRes.status).toBe(404);
    expect(problemRes.headers.get('content-type')).toBe('application/problem+json');
    expect(await problemRes.json()).toEqual(problemBody);

    const textRes = await GET(
      makeRequest('/api/proxy/md/runs'),
      makeParams(['md', 'runs']),
    );
    expect(textRes.status).toBe(500);
    expect(textRes.headers.get('content-type')).toBe('text/plain');
    expect(await textRes.text()).toBe('upstream plain text error');

    const noContentRes = await DELETE(
      makeRequest('/api/proxy/md/runs/1', 'DELETE'),
      makeParams(['md', 'runs', '1']),
    );
    expect(noContentRes.status).toBe(204);
  });

  it('returns 502 when backend fetch throws', async () => {
    mockGetToken.mockResolvedValue({ sub: '1', role: 'operator' });
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('ECONNREFUSED')));

    const res = await GET(
      makeRequest('/api/proxy/readyz'),
      makeParams(['readyz']),
    );
    expect(res.status).toBe(502);
    const body = await res.json();
    expect(body.error).toBe('Backend unavailable');
  });
});

describe('middleware', () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    vi.clearAllMocks();
    process.env = {
      ...originalEnv,
      NEXTAUTH_SECRET: 'test-shared-secret-at-least-32-chars!',
      ASTRAEUS_READ_ONLY_DEMO: 'false',
    };
  });

  afterEach(() => {
    process.env = { ...originalEnv };
  });

  it('exempts /api/proxy/* without redirecting unauthenticated requests to /login', async () => {
    mockGetToken.mockResolvedValue(null);

    const res = await middleware(makeRequest('/api/proxy/md/bars'));
    expect(res.status).toBe(200);
    expect(res.headers.get('location')).toBeNull();
  });

  it('uses slash-boundary matching for public paths', async () => {
    mockGetToken.mockResolvedValue(null);

    const proxyBypassAttempt = await middleware(makeRequest('/api/proxy-evil'));
    expect(proxyBypassAttempt.status).toBe(307);
    expect(proxyBypassAttempt.headers.get('location')).toContain('/login');

    const loginBypassAttempt = await middleware(makeRequest('/login-admin'));
    expect(loginBypassAttempt.status).toBe(307);
    expect(loginBypassAttempt.headers.get('location')).toContain('/login');
  });

  it('allows anonymous GET page reads when ASTRAEUS_READ_ONLY_DEMO=true', async () => {
    process.env.ASTRAEUS_READ_ONLY_DEMO = 'true';
    mockGetToken.mockResolvedValue(null);

    const getRes = await middleware(makeRequest('/data-health', 'GET'));
    expect(getRes.status).toBe(200);
    expect(getRes.headers.get('location')).toBeNull();

    const postRes = await middleware(makeRequest('/data-health', 'POST'));
    expect(postRes.status).toBe(307);
    expect(postRes.headers.get('location')).toContain('/login');
  });
});
