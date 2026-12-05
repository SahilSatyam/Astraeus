'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

interface NavItem {
  label: string;
  href: string;
  icon: string;
  group: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: 'Overview', href: '/', icon: '🏠', group: 'Workspace' },
  { label: 'Data Health', href: '/data-health', icon: '📊', group: 'Research' },
];

export function Sidebar() {
  const pathname = usePathname();

  const groups = [...new Set(NAV_ITEMS.map((item) => item.group))];

  return (
    <aside className="w-52 flex-shrink-0 border-r border-[var(--color-border)] bg-[var(--color-bg-surface)] overflow-y-auto">
      {/* Logo */}
      <div className="px-4 py-3 border-b border-[var(--color-border-muted)]">
        <Link href="/" className="block">
          <h1 className="text-sm font-bold text-[var(--color-text-primary)] tracking-tight">
            ASTRAEUS
          </h1>
          <p className="text-[10px] text-[var(--color-text-muted)]">Research Terminal</p>
        </Link>
      </div>

      {/* Navigation */}
      <nav className="py-2">
        {groups.map((group) => (
          <div key={group} className="mb-2">
            <h2 className="px-4 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
              {group}
            </h2>
            {NAV_ITEMS.filter((item) => item.group === group).map((item) => {
              const active =
                item.href === '/'
                  ? pathname === '/'
                  : pathname === item.href || Boolean(pathname?.startsWith(item.href + '/'));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2 px-4 py-1.5 text-xs transition-colors ${
                    active
                      ? 'bg-[var(--color-bg-elevated)] text-[var(--color-text-primary)] border-r-2 border-[var(--color-status-info)]'
                      : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-elevated)]'
                  }`}
                >
                  <span className="text-sm">{item.icon}</span>
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
    </aside>
  );
}
