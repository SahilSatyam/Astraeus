/**
 * Global client state via Zustand.
 *
 * Cross-tree shared state: selected ticker, command palette open state,
 * connection status, theme.
 */

import { create } from 'zustand';

interface AppState {
  selectedTicker: string | null;
  setSelectedTicker: (ticker: string | null) => void;

  // Command palette
  commandPaletteOpen: boolean;
  openCommandPalette: () => void;
  closeCommandPalette: () => void;
  toggleCommandPalette: () => void;

  // Connection status
  wsConnected: boolean;
  setWsConnected: (connected: boolean) => void;

  // Theme
  theme: 'dark' | 'high-contrast' | 'cividis';
  setTheme: (theme: 'dark' | 'high-contrast' | 'cividis') => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedTicker: null,
  setSelectedTicker: (ticker) => set({ selectedTicker: ticker }),

  commandPaletteOpen: false,
  openCommandPalette: () => set({ commandPaletteOpen: true }),
  closeCommandPalette: () => set({ commandPaletteOpen: false }),
  toggleCommandPalette: () =>
    set((state) => ({ commandPaletteOpen: !state.commandPaletteOpen })),

  wsConnected: false,
  setWsConnected: (connected) => set({ wsConnected: connected }),

  theme: 'dark',
  setTheme: (theme) => set({ theme }),
}));
