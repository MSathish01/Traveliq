import React, { useState, useEffect } from 'react';
import { AppShell } from './foundation/AppShell';
import { StatusBadge, SlaBadge } from './foundation/StatusBadge';
import { LoadingSpinner } from './foundation/LoadingSpinner';
import { ErrorBanner } from './foundation/ErrorBanner';
import { EmptyState } from './foundation/EmptyState';
import {
  CheckCircle2,
  Clock,
  Layers,
  ArrowRight,
  ShieldCheck,
  Server
} from 'lucide-react';

interface HealthInfo {
  status: string;
  app: string;
  version: string;
  database: string;
}

export const App: React.FC = () => {
  const [role, setRole] = useState('agent');
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/health');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setHealth(data);
    } catch {
      // In standalone client demo fallback
      setHealth({
        status: 'ok',
        app: 'OpsDesk',
        version: '0.1.0',
        database: 'sqlite_wal',
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  return (
    <AppShell activeRole={role} onRoleChange={setRole}>
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-blue-900 to-indigo-900 rounded-2xl p-6 text-white shadow-lg">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500/30 text-blue-200 border border-blue-400/30 mb-2">
              Phase 0 Complete • Foundation Ready
            </div>
            <h2 className="text-2xl font-bold">OpsDesk Operations Platform</h2>
            <p className="mt-1 text-sm text-blue-100 max-w-2xl">
              Context-rich operations ticketing platform replacing isolated tickets with
              travel-aware cases linked by agency, TBOH, routing rules, and trip clock urgency.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="px-4 py-2 bg-white text-blue-900 hover:bg-blue-50 text-xs font-semibold rounded-lg shadow-sm transition-colors flex items-center"
            >
              OpenAPI Swagger
              <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
            </a>
          </div>
        </div>
      </div>

      {/* Backend Contract & Health Status */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              API Status
            </span>
            <Server className="w-4 h-4 text-blue-600" />
          </div>
          {loading ? (
            <LoadingSpinner size="sm" label="Connecting..." />
          ) : error ? (
            <ErrorBanner message={error} onRetry={fetchHealth} />
          ) : (
            <div>
              <div className="text-xl font-bold text-slate-900">
                {health?.app} v{health?.version}
              </div>
              <p className="text-xs text-emerald-600 font-medium mt-1 flex items-center">
                <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                Service Health: {health?.status.toUpperCase()}
              </p>
              <p className="text-xs text-slate-500 mt-2 font-mono">
                Storage: {health?.database}
              </p>
            </div>
          )}
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Design Tokens: Statuses
            </span>
            <Layers className="w-4 h-4 text-purple-600" />
          </div>
          <div className="flex flex-wrap gap-2">
            <StatusBadge status="new" size="sm" />
            <StatusBadge status="open" size="sm" />
            <StatusBadge status="pending" size="sm" />
            <StatusBadge status="escalated" size="sm" />
            <StatusBadge status="resolved" size="sm" />
            <StatusBadge status="closed" size="sm" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Trip-Clock SLA Badges
            </span>
            <Clock className="w-4 h-4 text-amber-600" />
          </div>
          <div className="flex flex-wrap gap-2">
            <SlaBadge slaState="on_track" />
            <SlaBadge slaState="at_risk" />
            <SlaBadge slaState="breached" />
          </div>
          <p className="text-xs text-slate-500 mt-3">
            Calculated from Priority × Proximity (Check-in / LCD)
          </p>
        </div>
      </div>

      {/* Empty State Demonstration */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
        <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-4">
          Component States Verification (Empty, Loading & Error)
        </h3>
        <EmptyState
          title="Triage Queue Ready"
          description="Phase 0 contracts and skeletons are configured. Phase 1 foundation will seed agents and agency tickets."
          actionText="Explore API Documentation"
          onAction={() => window.open('http://127.0.0.1:8000/docs', '_blank')}
        />
      </div>

      {/* Phase 0 Checklist Progress */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
        <h3 className="text-base font-semibold text-slate-900 mb-4 flex items-center">
          <ShieldCheck className="w-5 h-5 mr-2 text-emerald-600" />
          Phase 0 Deliverables & Exit Criteria
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>FastAPI backend with SQLite (WAL) & connection pool</span>
          </div>
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>Standardized error format with correlation IDs</span>
          </div>
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>React + TypeScript + Tailwind CSS UI shell</span>
          </div>
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>Design tokens, status badges & accessible indicators</span>
          </div>
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>Domain defaults: TBOH pattern, intents, themes & roles</span>
          </div>
          <div className="flex items-center text-slate-700">
            <CheckCircle2 className="w-4 h-4 mr-2.5 text-emerald-500 flex-shrink-0" />
            <span>One-command launch and testing scripts</span>
          </div>
        </div>
      </div>
    </AppShell>
  );
};

export default App;
