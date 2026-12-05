import Link from 'next/link';

/**
 * Home page — quick overview with links to surviving analytical modules.
 */
export default function HomePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-[var(--color-text-primary)]">
          Astraeus Research Terminal
        </h1>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          Local-first quantitative research and portfolio risk workbench.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <QuickLink
          href="/data-health"
          title="Data Health"
          description="Market data ingestion runs, data gaps, and lineage"
          accent="var(--color-positive)"
        />
      </div>

      <div className="text-xs text-[var(--color-text-muted)] mt-8">
        Press <kbd className="px-1 py-0.5 rounded bg-[var(--color-bg-surface)]">⌘K</kbd> to open
        the command palette.
      </div>
    </div>
  );
}

function QuickLink({
  href,
  title,
  description,
  accent,
}: {
  href: string;
  title: string;
  description: string;
  accent: string;
}) {
  return (
    <Link
      href={href}
      className="block p-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-surface)] hover:bg-[var(--color-bg-elevated)] transition-colors"
    >
      <div className="flex items-center gap-2 mb-1">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: accent }} />
        <h2 className="text-sm font-medium text-[var(--color-text-primary)]">{title}</h2>
      </div>
      <p className="text-xs text-[var(--color-text-secondary)]">{description}</p>
    </Link>
  );
}
