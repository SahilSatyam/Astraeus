import { describe, it, expect, beforeEach } from 'vitest';
import { useAppStore } from './store';

describe('AppStore', () => {
  beforeEach(() => {
    // Reset store between tests
    useAppStore.setState({
      selectedTicker: null,
      commandPaletteOpen: false,
      wsConnected: false,
      theme: 'dark',
    });
  });

  it('has correct default state', () => {
    const state = useAppStore.getState();
    expect(state.selectedTicker).toBeNull();
    expect(state.commandPaletteOpen).toBe(false);
    expect(state.wsConnected).toBe(false);
    expect(state.theme).toBe('dark');
  });

  it('sets selected ticker', () => {
    useAppStore.getState().setSelectedTicker('AAPL');
    expect(useAppStore.getState().selectedTicker).toBe('AAPL');
  });

  it('toggles command palette', () => {
    expect(useAppStore.getState().commandPaletteOpen).toBe(false);
    useAppStore.getState().toggleCommandPalette();
    expect(useAppStore.getState().commandPaletteOpen).toBe(true);
    useAppStore.getState().toggleCommandPalette();
    expect(useAppStore.getState().commandPaletteOpen).toBe(false);
  });

  it('sets theme', () => {
    useAppStore.getState().setTheme('high-contrast');
    expect(useAppStore.getState().theme).toBe('high-contrast');
  });

  it('sets ws connected', () => {
    useAppStore.getState().setWsConnected(true);
    expect(useAppStore.getState().wsConnected).toBe(true);
  });
});
