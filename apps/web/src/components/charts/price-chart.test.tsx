import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';

const mockSetData = vi.fn();
const mockVolumeSetData = vi.fn();
const mockFitContent = vi.fn();
const mockApplyOptions = vi.fn();
const mockRemove = vi.fn();

const mockAddSeries = vi.fn((seriesDef: unknown) => {
  if (seriesDef === 'CandlestickSeriesToken') {
    return { setData: mockSetData };
  }
  return { setData: mockVolumeSetData };
});

const mockCreateChart = vi.fn(() => ({
  addSeries: mockAddSeries,
  priceScale: () => ({ applyOptions: mockApplyOptions }),
  timeScale: () => ({ fitContent: mockFitContent }),
  remove: mockRemove,
}));

vi.mock('lightweight-charts', () => ({
  createChart: mockCreateChart,
  ColorType: { Solid: 'solid' },
  LineStyle: { Dashed: 2 },
  CandlestickSeries: 'CandlestickSeriesToken',
  HistogramSeries: 'HistogramSeriesToken',
}));

import { PriceChart, type CandleData } from './price-chart';

describe('PriceChart (lightweight-charts v5)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('creates chart and calls addSeries with CandlestickSeries and HistogramSeries', async () => {
    const candles: CandleData[] = [
      {
        time: '2026-01-02',
        open: 100,
        high: 105,
        low: 99,
        close: 104,
        volume: 12000,
      },
      {
        time: '2026-01-03',
        open: 104,
        high: 106,
        low: 101,
        close: 102,
        volume: 9500,
      },
    ];

    const { unmount } = render(<PriceChart data={candles} height={320} />);

    await waitFor(() => {
      expect(mockCreateChart).toHaveBeenCalledTimes(1);
      expect(mockAddSeries).toHaveBeenCalledTimes(2);
    });

    expect(mockAddSeries).toHaveBeenNthCalledWith(
      1,
      'CandlestickSeriesToken',
      expect.objectContaining({
        upColor: '#3fb950',
        downColor: '#f85149',
      }),
    );
    expect(mockSetData).toHaveBeenCalledWith([
      { time: '2026-01-02', open: 100, high: 105, low: 99, close: 104 },
      { time: '2026-01-03', open: 104, high: 106, low: 101, close: 102 },
    ]);

    expect(mockAddSeries).toHaveBeenNthCalledWith(
      2,
      'HistogramSeriesToken',
      expect.objectContaining({
        priceScaleId: 'volume',
      }),
    );
    expect(mockVolumeSetData).toHaveBeenCalledWith([
      {
        time: '2026-01-02',
        value: 12000,
        color: 'rgba(63, 185, 80, 0.3)',
      },
      {
        time: '2026-01-03',
        value: 9500,
        color: 'rgba(248, 81, 73, 0.3)',
      },
    ]);
    expect(mockFitContent).toHaveBeenCalledTimes(1);

    unmount();
    expect(mockRemove).toHaveBeenCalledTimes(1);
  });

  it('omits HistogramSeries when candles have no volume', async () => {
    const candles: CandleData[] = [
      { time: '2026-01-02', open: 10, high: 12, low: 9, close: 11 },
    ];

    render(<PriceChart data={candles} />);

    await waitFor(() => {
      expect(mockAddSeries).toHaveBeenCalledTimes(1);
    });
    expect(mockAddSeries).toHaveBeenCalledWith(
      'CandlestickSeriesToken',
      expect.any(Object),
    );
  });
});
