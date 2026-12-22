import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  Clock,
  AlertTriangle,
  AlertOctagon,
  CheckCircle2,
  RefreshCw,
  ArrowRight,
  RotateCcw,
  Calendar,
  Bell,
} from 'lucide-react';
import { SimulationClockWidget } from '../sla/SimulationClockWidget';
import { SlaBadge } from '../sla/SlaBadge';
import { LoadingSpinner } from '../foundation/LoadingSpinner';
import { useTicketChanges } from '../hooks/useTicketChanges';

interface SlaTicketSummary {
  ticket_id: string;
  ref: string;
  priority: string;
  region: string;
  state: 'on_track' | 'at_risk' | 'breached';
  window_minutes: number;
  time_remaining_minutes: number;
  percent_consumed: number;
  due_at: string;
}

interface EscalationRecord {
  id: string;
  ticket_id: string;
  ticket_ref?: string;
  ticket_title?: string;
  ticket_priority?: string;
  from_owner_id: string | null;
  from_owner_name?: string | null;
  manager_id: string | null;
  manager_name?: string | null;
  reason_code: string;
  note: string | null;
  created_at: string;
  returned_at: string | null;
}

interface LeadDashboardViewProps {
  token: string;
  onSelectTicket?: (ticketId: string) => void;
}

interface DashboardSummary {
  queue_counts: {
    total_active: number;
    triage: number;
    assigned: number;
    my_queue: number;
    escalated: number;
    resolved: number;
    closed: number;
  };
  sla_health: {
    on_track: number;
    at_risk: number;
    breached: number;
  };
  priority_breakdown: Record<string, number>;
  regional_breakdown: Record<string, number>;
}

export const LeadDashboardView: React.FC<LeadDashboardViewProps> = ({
  token,
  onSelectTicket,
}) => {
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [slaTickets, setSlaTickets] = useState<SlaTicketSummary[]>([]);
  const [escalations, setEscalations] = useState<EscalationRecord[]>([]);
  const [workload, setWorkload] = useState<
    Array<{
      id: string;
      name: string;
      availability: string;
      capacity: number;
      active_tickets: number;
      utilization_pct: number;
      regions: string[];
    }>
  >([]);
  const [recalculating, setRecalculating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { changeCount, acknowledgeChanges } = useTicketChanges(token, 4000);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const [slaRes, escRes, sumRes, wlRes] = await Promise.all([
        fetch('/api/v1/sla/tickets', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/v1/sla/escalations', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/v1/dashboard/summary', {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/v1/routing/workload', {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      if (slaRes.ok) {
        const d = await slaRes.json();
        setSlaTickets(Array.isArray(d) ? d : d?.tickets || d?.items || []);
      }
      if (escRes.ok) {
        const d = await escRes.json();
        setEscalations(Array.isArray(d) ? d : d?.escalations || d?.items || []);
      }
      if (sumRes.ok) setSummary(await sumRes.json());
      if (wlRes.ok) {
        const w = await wlRes.json();
        setWorkload(Array.isArray(w) ? w : []);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchData();
  }, [token]);

  const handleRecalculate = async () => {
    try {
      setRecalculating(true);
      const res = await fetch('/api/v1/sla/recalculate', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Recalculation failed');
      await fetchData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to recalculate');
    } finally {
      setRecalculating(false);
    }
  };

  const handleReturnEscalation = async (ticketId: string) => {
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/escalation/return`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ note: 'Returned to operations from Lead Dashboard.' }),
      });
      if (!res.ok) throw new Error('Failed to return escalation');
      await fetchData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to return ticket');
    }
  };

  const safeSlaTickets = Array.isArray(slaTickets) ? slaTickets : [];
  const safeEscalations = Array.isArray(escalations) ? escalations : [];

  const onTrackCount = safeSlaTickets.filter((t) => t.state === 'on_track').length;
  const atRiskCount = safeSlaTickets.filter((t) => t.state === 'at_risk').length;
  const breachedCount = safeSlaTickets.filter((t) => t.state === 'breached').length;
  const activeEscalations = safeEscalations.filter((e) => !e.returned_at);

  return (
    <div className="space-y-6">
      {changeCount > 0 && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-3.5 shadow-sm flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-blue-900 font-semibold">
            <Bell className="h-4 w-4 text-blue-600" />
            <span>
              {changeCount} new ticket/SLA {changeCount === 1 ? 'update' : 'updates'} detected
            </span>
          </div>
          <button
            type="button"
            onClick={() => {
              acknowledgeChanges();
              void fetchData();
            }}
            className="rounded-md bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
          >
            Refresh Now
          </button>
        </div>
      )}
      {/* Top Banner / Actions */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Lead Dashboard &amp; SLA Control</h2>
          <p className="text-xs text-slate-500">
            Real-time travel SLA monitoring, simulation clock controls, and manager escalation desk.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRecalculate}
            disabled={recalculating}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${recalculating ? 'animate-spin' : ''}`} />
            Recalculate SLAs
          </button>
        </div>
      </div>

      {/* Operational Queue Health Ribbon */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2 text-xs">
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Total Active</span>
            <span className="text-lg font-bold text-slate-800">{summary.queue_counts.total_active}</span>
          </div>
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Triage Queue</span>
            <span className="text-lg font-bold text-amber-600">{summary.queue_counts.triage}</span>
          </div>
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Assigned</span>
            <span className="text-lg font-bold text-blue-600">{summary.queue_counts.assigned}</span>
          </div>
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Escalated</span>
            <span className="text-lg font-bold text-rose-600">{summary.queue_counts.escalated}</span>
          </div>
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Resolved</span>
            <span className="text-lg font-bold text-emerald-600">{summary.queue_counts.resolved}</span>
          </div>
          <div className="bg-white p-2.5 rounded-lg border border-slate-200 shadow-xs">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Closed</span>
            <span className="text-lg font-bold text-slate-500">{summary.queue_counts.closed}</span>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Total Monitored</span>
            <Clock className="h-4 w-4 text-slate-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">{slaTickets.length}</p>
          <p className="mt-0.5 text-[11px] text-slate-500">Active tickets with SLAs</p>
        </div>

        <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-emerald-800">On Track (&lt;75%)</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-emerald-900">{onTrackCount}</p>
          <p className="mt-0.5 text-[11px] text-emerald-700">Within resolution window</p>
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-amber-800">At Risk (&ge;75%)</span>
            <AlertTriangle className="h-4 w-4 text-amber-600 animate-bounce" />
          </div>
          <p className="mt-2 text-2xl font-bold text-amber-900">{atRiskCount}</p>
          <p className="mt-0.5 text-[11px] text-amber-700">Trip clock / window alert</p>
        </div>

        <div className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-rose-800">Breached / Escalated</span>
            <AlertOctagon className="h-4 w-4 text-rose-600 animate-pulse" />
          </div>
          <p className="mt-2 text-2xl font-bold text-rose-900">
            {breachedCount + activeEscalations.length}
          </p>
          <p className="mt-0.5 text-[11px] text-rose-700">
            {breachedCount} breached • {activeEscalations.length} escalated
          </p>
        </div>
      </div>

      {/* Main Grid: Simulation Clock & Active Escalations */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left Column: Interactive Simulation Clock Widget (OT13) */}
        <div className="lg:col-span-1 space-y-4">
          <SimulationClockWidget
            token={token}
            onClockAdvanced={() => void fetchData()}
          />

          <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-4 text-xs text-blue-900">
            <h4 className="font-semibold mb-1 flex items-center gap-1.5">
              <Calendar className="h-4 w-4 text-blue-600" />
              Regional Calendar &amp; Multipliers
            </h4>
            <p className="text-[11px] text-blue-800 leading-relaxed">
              Resolution windows factor in:
              <br />• <strong>Trip clock proximity:</strong> &lt;24h (0.25x), &lt;72h (0.50x), &lt;7d (0.75x)
              <br />• <strong>Regional holidays:</strong> Automatically skipped during due time calculation.
            </p>
          </div>
        </div>

        {/* Right Column: Active Manager Escalations (OT14) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-rose-600" />
                <h3 className="text-base font-bold text-slate-900">
                  Manager Escalation Desk ({activeEscalations.length})
                </h3>
              </div>
              <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[10px] font-bold text-rose-800">
                OT14 Active
              </span>
            </div>

            {loading ? (
              <div className="flex justify-center p-8">
                <LoadingSpinner label="Loading escalations..." />
              </div>
            ) : activeEscalations.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No active escalations. All tickets are currently handled by operational queues.
              </div>
            ) : (
              <div className="mt-3 divide-y divide-slate-100">
                {activeEscalations.map((esc) => (
                  <div
                    key={esc.id}
                    className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-rose-700">
                          {esc.ticket_ref || esc.ticket_id.slice(0, 8)}
                        </span>
                        <span className="rounded bg-rose-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-rose-800 uppercase">
                          {(esc.reason_code || 'escalation').replace(/_/g, ' ')}
                        </span>
                        {esc.ticket_priority && (
                          <span className="text-[10px] uppercase font-bold text-slate-500">
                            {esc.ticket_priority}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-700 line-clamp-1">
                        {esc.ticket_title || 'Escalated ticket'}
                      </p>
                      {esc.note && (
                        <p className="text-[11px] text-slate-500 italic bg-slate-50 p-1.5 rounded">
                          &ldquo;{esc.note}&rdquo;
                        </p>
                      )}
                      <div className="flex items-center gap-3 text-[10px] text-slate-400">
                        <span>Original Owner: {esc.from_owner_name || 'Unassigned'}</span>
                        <span>•</span>
                        <span>Manager: {esc.manager_name || 'Assigned'}</span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 sm:self-center">
                      <button
                        onClick={() => handleReturnEscalation(esc.ticket_id)}
                        className="inline-flex items-center gap-1 rounded bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                      >
                        <RotateCcw className="h-3 w-3 text-slate-500" />
                        Return
                      </button>
                      {onSelectTicket && (
                        <button
                          onClick={() => onSelectTicket(esc.ticket_id)}
                          className="inline-flex items-center gap-1 rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700"
                        >
                          View
                          <ArrowRight className="h-3 w-3" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* At-Risk & Breached Tickets Table */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-base font-bold text-slate-900 mb-3 flex items-center justify-between">
              <span>SLA Watchlist (At Risk &amp; Breached)</span>
              <span className="text-xs font-normal text-slate-500">
                {atRiskCount + breachedCount} requiring intervention
              </span>
            </h3>

            {safeSlaTickets.filter((t) => t.state !== 'on_track').length === 0 ? (
              <p className="text-xs text-slate-500 p-4 text-center">
                All open tickets are currently on track!
              </p>
            ) : (
              <div className="space-y-2">
                {safeSlaTickets
                  .filter((t) => t.state !== 'on_track')
                  .map((t) => (
                    <div
                      key={t.ticket_id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/50 p-2.5"
                    >
                      <div className="flex items-center gap-2.5">
                        <span className="font-mono text-xs font-bold text-slate-800">
                          {t.ref}
                        </span>
                        <SlaBadge
                          state={t.state}
                          timeRemainingMinutes={t.time_remaining_minutes}
                          percentConsumed={t.percent_consumed}
                          showDetails
                        />
                        {t.window_minutes != null && t.percent_consumed != null && (
                          <span className="text-[11px] text-slate-500">
                            Window: {t.window_minutes}m ({t.percent_consumed}% consumed)
                          </span>
                        )}
                      </div>

                      {onSelectTicket && (
                        <button
                          onClick={() => onSelectTicket(t.ticket_id)}
                          className="text-xs font-semibold text-blue-600 hover:text-blue-800"
                        >
                          Open &rarr;
                        </button>
                      )}
                    </div>
                  ))}
              </div>
            )}
          </div>

          {/* Agent Workload & Capacity Panel (Phase 2D) */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-base font-bold text-slate-900 mb-3 flex items-center justify-between">
              <span>Agent Workload &amp; Capacity</span>
              <span className="text-xs font-normal text-slate-500">
                {workload.length} active agents
              </span>
            </h3>
            {workload.length === 0 ? (
              <p className="text-xs text-slate-500 p-4 text-center">
                No agent workload records available.
              </p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                {workload.map((agent) => (
                  <div
                    key={agent.id}
                    className="rounded-lg border border-slate-200 bg-slate-50/50 p-3 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-xs font-semibold text-slate-900">{agent.name}</p>
                        <p className="text-[11px] text-slate-500">
                          {(agent.regions || []).join(', ') || 'Global'}
                        </p>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                          agent.availability === 'online' || agent.availability === 'active'
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        {agent.availability}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-600">
                      <span>
                        Load: <strong>{agent.active_tickets}</strong> / {agent.capacity}
                      </span>
                      <span className="font-mono">{agent.utilization_pct}%</span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-slate-200 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          agent.utilization_pct >= 80
                            ? 'bg-rose-600'
                            : agent.utilization_pct >= 50
                            ? 'bg-amber-500'
                            : 'bg-blue-600'
                        }`}
                        style={{ width: `${Math.min(100, agent.utilization_pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
