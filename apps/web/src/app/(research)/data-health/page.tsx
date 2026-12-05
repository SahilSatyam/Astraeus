'use client';

import { useQuery } from '@tanstack/react-query';
import { dataHealth } from '@/lib/api-client';
import { Pane, TwoPane } from '@/components/panels/three-pane';
import { StatusIndicator } from '@/components/semantic/status-indicator';
import { formatDate, formatTime, formatNumber } from '@/lib/formatters';

export default function DataHealthPage() {
  const {
    data: runs,
    isLoading: runsLoading,
    error: runsError,
  } = useQuery({
    queryKey: ['data-health', 'runs'],
    queryFn: () => dataHealth.getRuns({ limit: 20 }),
  });

  const {
    data: gaps,
    isLoading: gapsLoading,
    error: gapsError,
  } = useQuery({
    queryKey: ['data-health', 'gaps'],
    queryFn: () => dataHealth.getGaps(),
  });

  return (
    <div className="h-full flex flex-col gap-3">
      <div>
        <h1 className="text-base font-semibold">Data Health</h1>
        <p className="text-xs text-[var(--color-text-muted)] mt-1">
          Ingestion runs, data gaps, and lineage tracking.
        </p>
      </div>

      <TwoPane split="vertical" ratio="1fr 1fr">
        <Pane title="Recent Ingestion Runs">
          {runsLoading ? (
            <div className="text-sm text-[var(--color-text-muted)]">Loading...</div>
          ) : runsError ? (
            <div className="text-xs text-[var(--color-status-error)]" role="alert">
              {runsError instanceof Error ? runsError.message : 'Failed to load runs'}
            </div>
          ) : (
            <div className="overflow-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-[var(--color-border-muted)] text-[var(--color-text-muted)]">
                    <th className="text-left py-1.5 px-2">Source</th>
                    <th className="text-left py-1.5 px-2">Status</th>
                    <th className="text-right py-1.5 px-2">Rows Written</th>
                    <th className="text-left py-1.5 px-2">Started</th>
                  </tr>
                </thead>
                <tbody>
                  {(runs ?? []).map((run) => (
                    <tr key={run.run_id} className="border-b border-[var(--color-border-muted)]">
                      <td className="py-1.5 px-2 font-medium">{run.source}</td>
                      <td className="py-1.5 px-2"><StatusIndicator status={run.status} /></td>
                      <td className="py-1.5 px-2 text-right font-mono tabular-nums">
                        {formatNumber(run.rows_written, 0)}
                      </td>
                      <td className="py-1.5 px-2 text-[var(--color-text-muted)]">
                        {formatTime(run.started_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Pane>

        <Pane title="Data Gaps">
          {gapsLoading ? (
            <div className="text-sm text-[var(--color-text-muted)]">Loading...</div>
          ) : gapsError ? (
            <div className="text-xs text-[var(--color-status-error)]" role="alert">
              {gapsError instanceof Error ? gapsError.message : 'Failed to load gaps'}
            </div>
          ) : (gaps ?? []).length === 0 ? (
            <div className="text-center py-8 text-sm text-[var(--color-positive)]">
              ✓ No data gaps detected
            </div>
          ) : (
            <div className="overflow-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-[var(--color-border-muted)] text-[var(--color-text-muted)]">
                    <th className="text-left py-1.5 px-2">Symbol</th>
                    <th className="text-left py-1.5 px-2">Resolution</th>
                    <th className="text-left py-1.5 px-2">Expected</th>
                    <th className="text-left py-1.5 px-2">Detected</th>
                  </tr>
                </thead>
                <tbody>
                  {(gaps ?? []).map((gap, i) => (
                    <tr
                      key={`${gap.symbol}-${gap.resolution}-${gap.expected_ts}-${i}`}
                      className="border-b border-[var(--color-border-muted)]"
                    >
                      <td className="py-1.5 px-2 font-semibold">{gap.symbol}</td>
                      <td className="py-1.5 px-2">{gap.resolution}</td>
                      <td className="py-1.5 px-2 font-mono">{formatDate(gap.expected_ts)}</td>
                      <td className="py-1.5 px-2 font-mono">
                        {`${formatDate(gap.detected_at)} ${formatTime(gap.detected_at)}`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Pane>
      </TwoPane>
    </div>
  );
}
