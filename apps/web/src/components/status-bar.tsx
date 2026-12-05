'use client';

import { useQuery } from '@tanstack/react-query';
import { useAppStore } from '@/lib/store';

async function fetchBackendReadiness(): Promise<boolean> {
  try {
    const res = await fetch('/api/proxy/readyz', {
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) {
      return false;
    }
    const payload = (await res.json()) as { status?: string };
    return payload?.status === 'ok';
  } catch {
    return false;
  }
}

/**
 * Bottom status bar — always visible.
 * Shows: backend readiness connection state, selected ticker, keyboard hint.
 */
export function StatusBar() {
  const selectedTicker = useAppStore((state) => state.selectedTicker);

  const { data: connected = false } = useQuery({
    queryKey: ['health', 'readyz'],
    queryFn: fetchBackendReadiness,
    refetchInterval: 30_000,
    staleTime: 0,
    retry: false,
  });

  return (
    <footer className="h-6 flex items-center justify-between px-3 border-t border-[var(--color-border)] bg-[var(--color-bg-elevated)] text-[11px] text-[var(--color-text-muted)] select-none">
      {/* Left */}
      <div className="flex items-center gap-4">
        {/* Connection */}
        <span className="flex items-center gap-1">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              connected ? 'bg-[var(--color-status-active)]' : 'bg-[var(--color-status-error)]'
            }`}
          />
          {connected ? 'Connected' : 'Disconnected'}
        </span>
      </div>

      {/* Right */}
      <div className="flex items-center gap-4">
        {selectedTicker && <span>Ticker: {selectedTicker}</span>}
        <span>
          <kbd className="px-1 py-0.5 rounded bg-[var(--color-bg-surface)] text-[10px]">⌘K</kbd>{' '}
          Command Palette
        </span>
      </div>
    </footer>
  );
}
