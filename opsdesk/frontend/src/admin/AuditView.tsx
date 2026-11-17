import React, { useState, useEffect } from 'react';
import {
  RefreshCw,
  Search,
  Filter,
  ChevronDown,
  ChevronRight,
  Database,
  Lock,
} from 'lucide-react';
import { LoadingSpinner } from '../foundation/LoadingSpinner';

interface AuditItem {
  id: string;
  actor_id: string | null;
  actor_name: string;
  action: string;
  object_type: string;
  object_id: string | null;
  metadata: Record<string, any>;
  created_at: string | null;
}

interface AuditViewProps {
  token: string;
}

export const AuditView: React.FC<AuditViewProps> = ({ token }) => {
  const [events, setEvents] = useState<AuditItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionFilter, setActionFilter] = useState('');
  const [objectFilter, setObjectFilter] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchAuditEvents = async () => {
    try {
      setLoading(true);
      setError(null);
      const params = new URLSearchParams();
      if (actionFilter) params.append('action', actionFilter);
      if (objectFilter) params.append('object_type', objectFilter);
      params.append('limit', '100');

      const res = await fetch(`/api/v1/audit?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!res.ok) {
        if (res.status === 403) {
          throw new Error('Access denied: Audit log is restricted to Lead and Admin roles.');
        }
        throw new Error(`HTTP ${res.status}: Failed to load audit log`);
      }

      const data = await res.json();
      setEvents(data.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching audit log');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAuditEvents();
  }, [actionFilter, objectFilter]);

  return (
    <div className="space-y-6" data-testid="audit-log-view">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">System Audit Log</h2>
            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-bold bg-blue-100 text-blue-800 border border-blue-200">
              <Lock className="w-3 h-3 text-blue-600" />
              <span>APPEND-ONLY</span>
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Immutable operational ledger recording security, routing, and ticket lifecycle events (Section 9 compliance).
          </p>
        </div>

        <button
          onClick={fetchAuditEvents}
          disabled={loading}
          className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          data-testid="audit-refresh-btn"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 bg-white rounded-xl border border-slate-200 shadow-sm">
        <div>
          <label className="block text-[11px] font-semibold text-slate-600 mb-1 flex items-center space-x-1">
            <Filter className="w-3 h-3 text-slate-400" />
            <span>Filter by Action</span>
          </label>
          <input
            type="text"
            placeholder="e.g. auth.login, ticket.status_changed..."
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            className="w-full text-xs rounded-lg border border-slate-300 px-3 py-1.5 focus:border-blue-500 focus:outline-none"
            data-testid="audit-filter-action"
          />
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-slate-600 mb-1 flex items-center space-x-1">
            <Search className="w-3 h-3 text-slate-400" />
            <span>Filter by Object Type</span>
          </label>
          <input
            type="text"
            placeholder="e.g. ticket, user_session, config..."
            value={objectFilter}
            onChange={(e) => setObjectFilter(e.target.value)}
            className="w-full text-xs rounded-lg border border-slate-300 px-3 py-1.5 focus:border-blue-500 focus:outline-none"
            data-testid="audit-filter-object"
          />
        </div>
      </div>

      {/* Content */}
      {loading ? (
        <div className="p-12 text-center bg-white rounded-xl border border-slate-200 shadow-sm">
          <LoadingSpinner />
          <p className="mt-3 text-xs text-slate-500">Loading audit events...</p>
        </div>
      ) : error ? (
        <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-center space-y-3">
          <p className="text-xs text-rose-700 font-semibold">{error}</p>
          <button
            onClick={fetchAuditEvents}
            className="px-3 py-1 text-xs bg-rose-600 text-white rounded hover:bg-rose-700 font-medium"
          >
            Retry
          </button>
        </div>
      ) : events.length === 0 ? (
        <div className="p-12 text-center bg-white rounded-xl border border-slate-200 shadow-sm space-y-2">
          <Database className="w-8 h-8 mx-auto text-slate-300" />
          <p className="text-sm font-semibold text-slate-700">No Audit Events Found</p>
          <p className="text-xs text-slate-400">
            No events matched the selected filters. Clear filters to see complete history.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-600">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase text-[10px]">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {events.map((ev) => {
                  const isExpanded = expandedId === ev.id;
                  return (
                    <React.Fragment key={ev.id}>
                      <tr className="hover:bg-slate-50/70 transition">
                        <td className="px-4 py-3 font-mono text-[11px] text-slate-500">
                          {ev.created_at
                            ? new Date(ev.created_at).toLocaleString()
                            : '—'}
                        </td>
                        <td className="px-4 py-3 font-medium text-slate-800">
                          {ev.actor_name}
                        </td>
                        <td className="px-4 py-3">
                          <span className="inline-flex items-center px-2 py-0.5 rounded font-mono text-[11px] bg-slate-100 text-slate-800 border border-slate-200">
                            {ev.action}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono text-[11px] text-slate-500">
                          {ev.object_type}
                          {ev.object_id ? ` #${ev.object_id.slice(0, 8)}` : ''}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            onClick={() => setExpandedId(isExpanded ? null : ev.id)}
                            className="inline-flex items-center space-x-1 text-blue-600 hover:text-blue-800 font-semibold"
                            data-testid={`audit-toggle-${ev.id}`}
                          >
                            <span>{isExpanded ? 'Hide' : 'Inspect'}</span>
                            {isExpanded ? (
                              <ChevronDown className="w-3 h-3" />
                            ) : (
                              <ChevronRight className="w-3 h-3" />
                            )}
                          </button>
                        </td>
                      </tr>

                      {isExpanded && (
                        <tr className="bg-slate-50/50">
                          <td colSpan={5} className="px-6 py-3">
                            <div className="bg-slate-900 text-slate-200 p-3 rounded-lg font-mono text-[11px] overflow-x-auto shadow-inner">
                              <div className="text-slate-400 mb-1 font-sans text-[10px] font-semibold uppercase">
                                Event Payload Metadata:
                              </div>
                              <pre className="text-blue-300">
                                {JSON.stringify(ev.metadata, null, 2)}
                              </pre>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
