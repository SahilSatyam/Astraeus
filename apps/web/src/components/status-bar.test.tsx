import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StatusBar } from './status-bar';
import { useAppStore } from '@/lib/store';

function renderStatusBar() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <StatusBar />
    </QueryClientProvider>,
  );
}

describe('StatusBar', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAppStore.setState({ selectedTicker: null });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('shows Connected when /api/proxy/readyz returns 200 ok', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok', service: 'astraeus', checks: [] }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    renderStatusBar();

    await waitFor(() => {
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/proxy/readyz',
      expect.objectContaining({
        headers: { Accept: 'application/json' },
      }),
    );
  });

  it('shows Disconnected when /api/proxy/readyz returns 503', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ status: 503, detail: 'Dependency unavailable.' }), {
          status: 503,
          headers: { 'content-type': 'application/problem+json' },
        }),
      ),
    );

    renderStatusBar();

    await waitFor(() => {
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });
  });

  it('treats 401 quietly as Disconnected without console errors', async () => {
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: 'Unauthorized' }), {
          status: 401,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    );

    renderStatusBar();

    await waitFor(() => {
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });
    expect(errorSpy).not.toHaveBeenCalled();
    errorSpy.mockRestore();
  });

  it('shows Disconnected on network failure and renders selected ticker', async () => {
    useAppStore.setState({ selectedTicker: 'AAPL' });
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network down')));

    renderStatusBar();

    await waitFor(() => {
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });
    expect(screen.getByText('Ticker: AAPL')).toBeInTheDocument();
  });
});
