import React from 'react';
import {
  Compass,
  Layers,
  Inbox,
  AlertTriangle,
  BarChart3,
  Settings,
  Shield,
  LifeBuoy
} from 'lucide-react';

interface AppShellProps {
  children: React.ReactNode;
  activeRole?: string;
  onRoleChange?: (role: string) => void;
}

export const AppShell: React.FC<AppShellProps> = ({
  children,
  activeRole = 'Agent',
  onRoleChange,
}) => {
  const roles = [
    { id: 'requester', label: 'Requester (Agency)' },
    { id: 'agent', label: 'Agent (Operations)' },
    { id: 'escalation_manager', label: 'Escalation Manager' },
    { id: 'lead', label: 'Lead / Admin' },
  ];

  return (
    <div className="flex h-screen bg-slate-50 text-slate-800">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900 text-slate-300 flex flex-col justify-between border-r border-slate-800">
        <div>
          {/* Brand Header */}
          <div className="flex items-center space-x-3 px-6 py-5 border-b border-slate-800">
            <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold shadow-md">
              <Compass className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-wide">OpsDesk</h1>
              <p className="text-xs text-slate-400">TBO Travel Ops Engine</p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="px-4 py-4 space-y-1">
            <a
              href="#queues"
              className="flex items-center px-3 py-2 text-sm font-medium rounded-lg bg-slate-800 text-white"
            >
              <Inbox className="w-4 h-4 mr-3 text-blue-400" />
              Queues & Triage
            </a>
            <a
              href="#escalations"
              className="flex items-center px-3 py-2 text-sm font-medium rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <AlertTriangle className="w-4 h-4 mr-3 text-red-400" />
              Escalation Desk
            </a>
            <a
              href="#insights"
              className="flex items-center px-3 py-2 text-sm font-medium rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <BarChart3 className="w-4 h-4 mr-3 text-emerald-400" />
              Insights & Themes
            </a>
            <a
              href="#cases"
              className="flex items-center px-3 py-2 text-sm font-medium rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <Layers className="w-4 h-4 mr-3 text-purple-400" />
              Linked Cases
            </a>
            <a
              href="#admin"
              className="flex items-center px-3 py-2 text-sm font-medium rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <Settings className="w-4 h-4 mr-3 text-slate-400" />
              Configuration
            </a>
          </nav>
        </div>

        {/* User / Role Switcher Demo footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/40">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Demo Persona
            </span>
            <Shield className="w-3.5 h-3.5 text-blue-400" />
          </div>
          <select
            value={activeRole.toLowerCase()}
            onChange={(e) => onRoleChange?.(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-md text-xs text-white p-2 focus:ring-1 focus:ring-blue-500 focus:outline-none"
          >
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                {r.label}
              </option>
            ))}
          </select>
          <div className="mt-3 flex items-center text-xs text-slate-500">
            <LifeBuoy className="w-3.5 h-3.5 mr-1.5 text-slate-400" />
            <span>VOYAGEHACK 4.0 Phase 0</span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <span className="text-sm font-semibold text-slate-700">Workspace:</span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200">
              Middle East & Europe Ops
            </span>
          </div>
          <div className="flex items-center space-x-4">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
              <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-ping" />
              API Connected
            </span>
            <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center font-bold text-xs text-slate-700">
              TD
            </div>
          </div>
        </header>

        {/* Scrollable Page Body */}
        <main className="flex-1 overflow-y-auto p-8">
          <div className="max-w-7xl mx-auto space-y-6">{children}</div>
        </main>
      </div>
    </div>
  );
};
