import React, { useState, useMemo } from 'react';
import {
  Compass,
  Inbox,
  AlertTriangle,
  BarChart3,
  Settings,
  Shield,
  LifeBuoy,
  Home,
  FileSpreadsheet,
  Users,
  ShieldCheck,
  LogOut,
  Menu,
  X,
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
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems = useMemo(
    () => [
      { id: 'home', label: 'Home', icon: Home, roles: ['requester', 'agent', 'lead', 'admin', 'escalation_manager'] },
      { id: 'new-ticket', label: 'New ticket', icon: Inbox, roles: ['requester', 'agent', 'lead', 'admin'] },
      { id: 'my-tickets', label: 'My tickets', icon: Inbox, roles: ['requester', 'agent', 'lead', 'admin'] },
      { id: 'queues', label: 'Queues & Triage', icon: Inbox, roles: ['agent', 'lead', 'admin'] },
      { id: 'intake', label: 'Intake Review', icon: Shield, roles: ['agent', 'lead', 'admin', 'escalation_manager'] },
      { id: 'escalations', label: 'Escalation Desk', icon: AlertTriangle, roles: ['escalation_manager', 'lead', 'admin'] },
      { id: 'insights', label: 'Insights & Themes', icon: BarChart3, roles: ['lead', 'admin'] },
      { id: 'reports', label: 'Reports & Export', icon: FileSpreadsheet, roles: ['agent', 'lead', 'admin', 'requester'] },
      { id: 'users', label: 'Users & Demo Personas', icon: Users, roles: ['lead', 'admin'] },
      { id: 'config', label: 'System Configuration', icon: Settings, roles: ['lead', 'admin'] },
      { id: 'audit', label: 'Audit Trail', icon: ShieldCheck, roles: ['lead', 'admin'] },
      { id: 'archive', label: 'Archive Management', icon: LifeBuoy, roles: ['lead', 'admin'] },
    ],
    [],
  );

  const visibleNavItems = navItems.filter((item) => item.roles.includes(activeRole));

  return (
    <div className="flex h-screen bg-app-bg text-ink-primary overflow-hidden">
      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/30 md:hidden transition-opacity"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar (Light Theme: White Surface + 1px Right Border) */}
      <aside
        className={[
          'fixed inset-y-0 left-0 z-50 w-72 bg-app-surface text-ink-secondary flex flex-col justify-between border-r border-app-border transition-transform duration-200 ease-in-out md:static md:w-64 md:translate-x-0 shrink-0',
          mobileMenuOpen ? 'translate-x-0 shadow-md' : '-translate-x-full md:translate-x-0',
        ].join(' ')}
      >
        <div className="overflow-y-auto">
          <div className="flex items-center justify-between px-4 py-4 border-b border-app-border">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 rounded-control bg-accent-tint border border-app-border-strong flex items-center justify-center text-accent">
                <Compass className="w-4 h-4" />
              </div>
              <div>
                <h1 className="text-sm font-semibold text-ink-primary tracking-tight">OpsDesk</h1>
                <p className="text-[11px] text-ink-muted">Travel operations</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              className="md:hidden p-1.5 rounded-control text-ink-muted hover:text-ink-primary hover:bg-app-subtle transition"
              aria-label="Close navigation menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="px-4 pt-4 pb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Workspace
            </span>
          </div>

          <nav className="px-3 py-2 space-y-1" aria-label="Sidebar navigation">
            {visibleNavItems.map(({ id, label, icon: Icon }) => {
              const isActive = activeView === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => {
                    onViewChange(id);
                    setMobileMenuOpen(false);
                  }}
                  aria-current={isActive ? 'page' : undefined}
                  className={[
                    'flex w-full items-center rounded-control px-3 py-2 text-[13px] transition-colors group cursor-pointer',
                    isActive
                      ? 'bg-accent-tint text-accent font-semibold border-l-2 border-accent pl-2.5'
                      : 'text-ink-secondary font-medium hover:text-ink-primary hover:bg-app-subtle',
                  ].join(' ')}
                >
                  <Icon
                    className={[
                      'mr-3 h-4 w-4 shrink-0 transition-colors',
                      isActive ? 'text-accent' : 'text-ink-muted group-hover:text-ink-primary',
                    ].join(' ')}
                  />
                  <span>{label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-app-border bg-app-bg/60">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[11px] font-medium text-ink-muted">
              Signed in
            </span>
            <Shield className="w-3.5 h-3.5 text-ink-muted" />
          </div>
          <div className="text-[13px] font-semibold text-ink-primary truncate">{userName}</div>
          <div className="capitalize text-xs text-ink-secondary">{(activeRole || '').replace(/_/g, ' ')}</div>
          <p className="mt-2 text-[11px] text-ink-muted">
            Demo environment &middot; synthetic data
          </p>
          <div className="mt-2.5 flex items-center justify-between pt-2.5 border-t border-app-border">
            <div className="flex items-center text-[11px] text-ink-muted">
              <LifeBuoy className="w-3.5 h-3.5 mr-1.5 text-ink-muted" />
              <span>Prototype build</span>
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex items-center gap-1 text-xs font-medium text-ink-secondary hover:text-semantic-danger-text transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header: White Surface, 1px Bottom Border, No Shadow */}
        <header className="h-14 bg-app-surface border-b border-app-border px-4 sm:px-6 md:px-8 flex items-center justify-between shrink-0">
          <div className="flex items-center space-x-2 sm:space-x-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden p-2 -ml-1.5 rounded-control text-ink-secondary hover:text-ink-primary hover:bg-app-subtle transition cursor-pointer"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="hidden sm:inline text-xs font-medium text-ink-muted shrink-0">Workspace</span>
            <span className="px-2 py-0.5 rounded-control text-xs font-medium bg-accent-tint text-accent capitalize truncate">
              {(activeRole || '').replace(/_/g, ' ')}
            </span>
          </div>
          <div className="flex items-center space-x-3 shrink-0">
            <span className="hidden sm:inline-flex items-center text-xs text-ink-secondary">
              <span className="w-2 h-2 rounded-full bg-semantic-success-text mr-1.5" />
              Demo environment
            </span>
            <span className="sm:hidden flex items-center" title="Demo environment">
              <span className="w-2 h-2 rounded-full bg-semantic-success-text" />
            </span>
            <div className="w-8 h-8 rounded-full bg-app-subtle border border-app-border flex items-center justify-center font-semibold text-xs text-ink-primary">
              {userName.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase() || 'OP'}
            </div>
          </div>
        </header>

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 md:p-8 bg-app-bg">
          <div className="mx-auto max-w-7xl space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
