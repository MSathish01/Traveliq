import React, { useMemo } from 'react';
import {
  Compass,
  Inbox,
  AlertTriangle,
  BarChart3,
  Settings,
  Shield,
  LifeBuoy,
  LogOut,
  Home,
} from 'lucide-react';

interface AppShellProps {
  children: React.ReactNode;
  activeRole: string;
  userName: string;
  activeView: string;
  onViewChange: (view: string) => void;
  onLogout: () => void;
}

export const AppShell: React.FC<AppShellProps> = ({
  children,
  activeRole,
  userName,
  activeView,
  onViewChange,
  onLogout,
}) => {
  const navItems = useMemo(
    () => [
      { id: 'home', label: 'Home', icon: Home, roles: ['requester', 'agent', 'lead', 'admin', 'escalation_manager'] },
      { id: 'new-ticket', label: 'New ticket', icon: Inbox, roles: ['requester', 'agent', 'lead', 'admin'] },
      { id: 'my-tickets', label: 'My tickets', icon: Inbox, roles: ['requester', 'agent', 'lead', 'admin'] },
      { id: 'queues', label: 'Queues & Triage', icon: Inbox, roles: ['agent', 'lead', 'admin'] },
      { id: 'escalations', label: 'Escalation Desk', icon: AlertTriangle, roles: ['escalation_manager', 'lead', 'admin'] },
      { id: 'insights', label: 'Insights & Themes', icon: BarChart3, roles: ['lead', 'admin'] },
      { id: 'admin', label: 'Configuration', icon: Settings, roles: ['lead', 'admin'] },
    ],
    [],
  );

  const visibleNavItems = navItems.filter((item) => item.roles.includes(activeRole));

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-800 md:h-screen md:min-h-0 md:flex-row">
      <aside className="hidden w-64 shrink-0 flex-col justify-between border-r border-slate-800 bg-slate-900 text-slate-300 md:flex">
        <div>
          <div className="flex items-center space-x-3 px-6 py-5 border-b border-slate-800">
            <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold shadow-md">
              <Compass className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-wide">OpsDesk</h1>
              <p className="text-xs text-slate-400">TBO Travel Ops Engine</p>
            </div>
          </div>

          <nav className="px-4 py-4 space-y-1" aria-label="Sidebar navigation">
            {visibleNavItems.map(({ id, label, icon: Icon }) => {
              const isActive = activeView === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => onViewChange(id)}
                  aria-current={isActive ? 'page' : undefined}
                  className={[
                    'flex w-full items-center rounded-lg px-3 py-2 text-sm font-medium transition-all',
                    isActive ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white hover:bg-slate-800',
                  ].join(' ')}
                >
                  <Icon className="mr-3 h-4 w-4 text-blue-400" />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-slate-800 bg-slate-950/40">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Signed in as
            </span>
            <Shield className="w-3.5 h-3.5 text-blue-400" />
          </div>
          <div className="text-sm font-medium text-white">{userName}</div>
          <div className="capitalize text-xs text-slate-400">{activeRole.replace(/_/g, ' ')}</div>
          <div className="mt-3 flex items-center justify-between">
            <div className="flex items-center text-xs text-slate-500">
              <LifeBuoy className="w-3.5 h-3.5 mr-1.5 text-slate-400" />
              <span>OpsDesk Phase 10</span>
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex items-center gap-1 text-xs text-slate-300 hover:text-white"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-h-0 min-w-0 flex-1 flex-col md:overflow-hidden">
        <header className="flex min-h-16 items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3 sm:px-6 md:h-16 md:px-8 md:py-0">
          <div className="flex min-w-0 items-center gap-3 md:hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-md">
              <Compass className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-bold tracking-wide text-slate-900">OpsDesk</h1>
              <p className="truncate text-xs text-slate-500">{userName}</p>
            </div>
          </div>
          <div className="hidden items-center space-x-4 md:flex">
            <span className="text-sm font-semibold text-slate-700">Workspace:</span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200 capitalize">
              {activeRole.replace(/_/g, ' ')}
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-3 md:gap-4">
            <span className="hidden items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 sm:inline-flex">
              <span className="mr-2 h-2 w-2 animate-ping rounded-full bg-emerald-500" />
              Secure session
            </span>
            <div className="hidden max-w-40 truncate text-sm font-medium text-slate-700 md:block">{userName}</div>
            <div className="hidden h-8 w-8 items-center justify-center rounded-full bg-slate-200 text-xs font-bold text-slate-700 md:flex">
              TD
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900 md:hidden"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign out</span>
            </button>
          </div>
        </header>

        <nav className="mobile-nav flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-3 py-2 md:hidden" aria-label="Primary navigation">
          {visibleNavItems.map(({ id, label, icon: Icon }) => {
            const isActive = activeView === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onViewChange(id)}
                aria-current={isActive ? 'page' : undefined}
                className={[
                  'flex min-h-10 shrink-0 items-center gap-2 rounded-lg px-3 text-sm font-medium transition-colors',
                  isActive ? 'bg-blue-50 text-blue-800' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
                ].join(' ')}
              >
                <Icon className="h-4 w-4" />
                {label}
              </button>
            );
          })}
        </nav>

        <main className="min-w-0 flex-1 overflow-y-auto p-4 sm:p-6 md:p-8">
          <div className="mx-auto max-w-7xl space-y-5 sm:space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
