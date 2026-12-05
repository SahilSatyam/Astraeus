import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import type { ReactNode } from 'react';

const mockPush = vi.fn();

vi.mock('next/navigation', () => ({
  usePathname: () => '/',
  useRouter: () => ({ push: mockPush }),
}));

vi.mock('next/link', () => ({
  default: ({ href, children, ...props }: { href: string; children: ReactNode }) => (
    <a href={href} {...props}>
      {children}
    </a>
  ),
}));

import { Sidebar } from './sidebar';
import { CommandPalette } from './command-palette';
import HomePage from '@/app/page';
import { useAppStore } from '@/lib/store';
import { ApiError, dataHealth } from '@/lib/api-client';

const ALLOWED_HREFS = new Set(['/', '/data-health', '/login']);

describe('Surviving Navigation & API Client', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAppStore.setState({ commandPaletteOpen: false });
    if (typeof globalThis.ResizeObserver === 'undefined') {
      globalThis.ResizeObserver = class ResizeObserver {
        observe() {}
        unobserve() {}
        disconnect() {}
      };
    }
    if (!Element.prototype.scrollIntoView) {
      Element.prototype.scrollIntoView = vi.fn();
    }
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('Sidebar links resolve strictly to surviving routes', () => {
    render(<Sidebar />);
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);

    for (const link of links) {
      const href = link.getAttribute('href');
      expect(href).toBeTruthy();
      expect(ALLOWED_HREFS.has(href!)).toBe(true);
    }
    expect(screen.getByRole('link', { name: /Data Health/i })).toHaveAttribute(
      'href',
      '/data-health',
    );
  });

  it('HomePage links resolve strictly to surviving routes without dead or approval links', () => {
    render(<HomePage />);
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);

    for (const link of links) {
      const href = link.getAttribute('href');
      expect(href).toBeTruthy();
      expect(ALLOWED_HREFS.has(href!)).toBe(true);
    }
    expect(screen.queryByText(/Recommendations/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/AI Copilot/i)).not.toBeInTheDocument();
  });

  it('CommandPalette only exposes surviving routes and navigates via router.push', () => {
    useAppStore.setState({ commandPaletteOpen: true });
    render(<CommandPalette />);

    expect(screen.getByText('Go to Overview')).toBeInTheDocument();
    expect(screen.getByText('Go to Data Health')).toBeInTheDocument();
    expect(screen.queryByText(/Recommendations/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Portfolio/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Backtests/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Copilot/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByText('Go to Data Health'));
    expect(mockPush).toHaveBeenCalledWith('/data-health');
  });

  it('api-client routes through /api/proxy and propagates RFC 7807 ProblemDetails', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'content-type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            type: 'https://astraeus.dev/errors/astraeus.api.forbidden',
            title: 'Forbidden',
            status: 403,
            detail: 'Insufficient role',
            code: 'astraeus.api.forbidden',
          }),
          {
            status: 403,
            headers: { 'content-type': 'application/problem+json' },
          },
        ),
      );
    vi.stubGlobal('fetch', fetchMock);

    await dataHealth.getRuns({ limit: 20 });
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/proxy/md/runs?limit=20',
      expect.any(Object),
    );

    await expect(dataHealth.getGaps()).rejects.toMatchObject({
      name: 'ApiError',
      status: 403,
      message: 'API Error 403: Insufficient role',
      body: expect.objectContaining({ code: 'astraeus.api.forbidden' }),
    });
    expect(ApiError).toBeDefined();
  });
});
