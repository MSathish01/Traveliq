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
    <div className="flex h-screen bg-[#F7F9FC] text-[#172033] overflow-hidden">
      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/60 backdrop-blur-xs md:hidden transition-opacity"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar (Responsive Slide-Over on Mobile, Persistent on Desktop) */}
      <aside
        className={[
          'fixed inset-y-0 left-0 z-50 w-72 bg-[#111827] text-slate-300 flex flex-col justify-between border-r border-slate-800/80 transition-transform duration-200 ease-in-out md:static md:w-64 md:translate-x-0 shrink-0',
          mobileMenuOpen ? 'translate-x-0 shadow-2xl' : '-translate-x-full md:translate-x-0',
        ].join(' ')}
      >
        <div className="overflow-y-auto">
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
            <div className="flex items-center space-x-3">
              <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center text-white font-bold shadow-sm">
                <Compass className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-base font-bold text-white tracking-wide">OpsDesk</h1>
                <p className="text-[11px] text-slate-400">Travel Ops & SLA Engine</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
              aria-label="Close navigation menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <nav className="px-3 py-4 space-y-1" aria-label="Sidebar navigation">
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
                    'flex w-full items-center rounded-lg px-3 py-2.5 text-xs font-medium transition-all group cursor-pointer',
                    isActive
                      ? 'bg-blue-600/15 text-blue-400 font-semibold border-l-2 border-blue-500 pl-2.5'
                      : 'text-slate-400 hover:text-white hover:bg-white/5',
                  ].join(' ')}
                >
                  <Icon
                    className={[
                      'mr-3 h-4 w-4 shrink-0 transition-colors',
                      isActive ? 'text-blue-400' : 'text-slate-400 group-hover:text-slate-200',
                    ].join(' ')}
                  />
                  <span>{label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-slate-800/80 bg-slate-950/40">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Authenticated Session
            </span>
            <Shield className="w-3.5 h-3.5 text-blue-400" />
          </div>
          <div className="text-xs font-semibold text-white truncate">{userName}</div>
          <div className="capitalize text-[11px] text-slate-400">{(activeRole || '').replace(/_/g, ' ')}</div>
          <div className="mt-3 flex items-center justify-between pt-2 border-t border-slate-800/60">
            <div className="flex items-center text-[11px] text-slate-400">
              <LifeBuoy className="w-3.5 h-3.5 mr-1.5 text-slate-400" />
              <span>v0.1.0 (Prod)</span>
            </div>
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-300 hover:text-rose-300 transition-colors cursor-pointer"
            >
              <LogOut className="w-3 h-3" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-white border-b border-slate-200/80 px-4 sm:px-6 md:px-8 flex items-center justify-between shadow-2xs shrink-0">
          <div className="flex items-center space-x-2 sm:space-x-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden p-2 -ml-1.5 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition cursor-pointer"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="hidden sm:inline text-xs font-medium text-slate-500 shrink-0">Active Workspace:</span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200/70 capitalize truncate">
              {(activeRole || '').replace(/_/g, ' ')}
            </span>
          </div>
          <div className="flex items-center space-x-2.5 sm:space-x-4 shrink-0">
            <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200/70">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5" />
              Operational Online
            </span>
            <span className="sm:hidden flex items-center" title="Operational Online">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 ring-4 ring-emerald-100" />
            </span>
            <div className="w-8 h-8 rounded-full bg-slate-100 border border-slate-200 flex items-center justify-center font-bold text-xs text-slate-700">
              {userName.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase() || 'OP'}
            </div>
          </div>
        </header>

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 md:p-8 bg-[#F7F9FC]">
          <div className="mx-auto max-w-7xl space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
