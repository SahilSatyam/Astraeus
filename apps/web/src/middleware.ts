/**
 * Next.js middleware — enforces authentication on protected UI routes.
 *
 * - /api/proxy/* is exempted on a slash boundary so the BFF route handler
 *   enforces 401/403 directly without redirecting API calls to /login.
 * - When ASTRAEUS_READ_ONLY_DEMO=true, unauthenticated GET/HEAD page reads
 *   are permitted to pass through.
 */

import { getToken } from 'next-auth/jwt';
import { NextRequest, NextResponse } from 'next/server';

const PUBLIC_PATHS = [
  '/login',
  '/api/auth',
  '/api/health',
  '/api/proxy',
  '/_next',
  '/favicon.ico',
];

function isPublicPath(pathname: string): boolean {
  return PUBLIC_PATHS.some(
    (publicPath) =>
      pathname === publicPath || pathname.startsWith(`${publicPath}/`),
  );
}

function isReadOnlyDemo(): boolean {
  const raw = (process.env.ASTRAEUS_READ_ONLY_DEMO ?? '').trim().toLowerCase();
  return raw === 'true' || raw === '1' || raw === 'yes' || raw === 'on';
}

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (isPublicPath(pathname)) {
    return NextResponse.next();
  }

  // Allow static files outside /api/
  if (pathname.includes('.') && !pathname.startsWith('/api/')) {
    return NextResponse.next();
  }

  const token = await getToken({
    req: request,
    secret: process.env.NEXTAUTH_SECRET,
  });

  if (!token) {
    const method = request.method.toUpperCase();
    if (isReadOnlyDemo() && (method === 'GET' || method === 'HEAD')) {
      const response = NextResponse.next();
      response.headers.set('x-user-subject', 'demo');
      response.headers.set('x-user-role', 'viewer');
      return response;
    }

    const loginUrl = new URL('/login', request.url);
    loginUrl.searchParams.set('callbackUrl', pathname);
    return NextResponse.redirect(loginUrl);
  }

  const response = NextResponse.next();
  response.headers.set(
    'x-user-subject',
    token.sub || (token.name as string) || 'unknown',
  );
  response.headers.set('x-user-role', (token.role as string) || 'operator');

  return response;
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
