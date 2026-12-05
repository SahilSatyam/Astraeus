'use client';

import { useAppStore } from '@/lib/store';

/**
 * Bottom status bar — always visible.
 * Shows: connection state, selected ticker, keyboard hint.
 */
export function StatusBar() {
  const { wsConnected, selectedTicker } = useAppStore();

  return (
    <footer className="h-6 flex items-center justify-between px-3 border-t border-[var(--color-border)] bg-[var(--color-bg-elevated)] text-[11px] text-[var(--color-text-muted)] select-none">
      {/* Left */}
      <div className="flex items-center gap-4">
        {/* Connection */}
        <span className="flex items-center gap-1">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              wsConnected ? 'bg-[var(--color-status-active)]' : 'bg-[var(--color-status-error)]'
            }`}
          />
          {wsConnected ? 'Connected' : 'Disconnected'}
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
