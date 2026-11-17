import React, { useMemo } from 'react';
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
      { id: 'intake', label: 'Intake Review', icon: Shield, roles: ['agent', 'lead', 'admin', 'escalation_manager'] },
      { id: 'escalations', label: 'Escalation Desk', icon: AlertTriangle, roles: ['escalation_manager', 'lead', 'admin'] },
      { id: 'insights', label: 'Insights & Themes', icon: BarChart3, roles: ['lead', 'admin'] },
      { id: 'reports', label: 'Reports & Export', icon: FileSpreadsheet, roles: ['agent', 'lead', 'admin', 'requester'] },
      { id: 'users', label: 'Users & Demo Personas', icon: Users, roles: ['lead', 'admin'] },
      { id: 'config', label: 'System Configuration', icon: Settings, roles: ['lead', 'admin'] },
      { id: 'audit', label: 'Audit Trail', icon: ShieldCheck, roles: ['lead', 'admin'] },
    ],
    [],
  );

  const visibleNavItems = navItems.filter((item) => item.roles.includes(activeRole));

  return (
    <div className="flex h-screen bg-slate-50 text-slate-800">
      <aside className="w-64 bg-slate-900 text-slate-300 flex flex-col justify-between border-r border-slate-800">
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

      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <span className="text-sm font-semibold text-slate-700">Workspace:</span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200 capitalize">
              {activeRole.replace(/_/g, ' ')}
            </span>
          </div>
          <div className="flex items-center space-x-4">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
              <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-ping" />
              Secure session
            </span>
            <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center font-bold text-xs text-slate-700">
              TD
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-8">
          <div className="mx-auto max-w-7xl space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
