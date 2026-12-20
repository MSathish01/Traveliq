import React, { useState, useEffect } from 'react';
import { StatusBadge } from '../foundation/StatusBadge';
import { LoadingSpinner } from '../foundation/LoadingSpinner';
import { EmptyState } from '../foundation/EmptyState';
import { TicketData } from '../tickets/TicketDetailView';
import {
  Inbox,
  UserCheck,
  Globe,
  Tag,
  Link2,
  RefreshCw,
  Search,
  Filter,
  User,
  ShieldAlert,
  Bell,
  Calendar,
} from 'lucide-react';
import { SlaBadge } from '../sla/SlaBadge';
import { useTicketChanges } from '../hooks/useTicketChanges';

interface QueuesResponse {
  triage: TicketData[];
  my_queue: TicketData[];
  by_region: TicketData[];
  by_intent: TicketData[];
  linked_cases: TicketData[];
  escalation?: TicketData[];
}

interface QueuesViewProps {
  token: string;
  userRole?: string;
  onSelectTicket: (ticketId: string) => void;
  onNewTicketClick?: () => void;
}

export const QueuesView: React.FC<QueuesViewProps> = ({
  token,
  onSelectTicket,
  onNewTicketClick,
}) => {
  const [queues, setQueues] = useState<QueuesResponse | null>(null);
  const [activeTab, setActiveTab] = useState<'triage' | 'my_queue' | 'by_region' | 'by_intent' | 'linked_cases' | 'escalation'>('triage');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [regionFilter, setRegionFilter] = useState('');
  const [intentFilter, setIntentFilter] = useState('');

  // T8: Near-real-time change detection (<5s polling)
  const {
    changeCount,
    acknowledgeChanges,
  } = useTicketChanges(token, 4000);

  const fetchQueues = async () => {
    try {
      setLoading(true);
      setError(null);
      const params = new URLSearchParams();
      if (regionFilter) params.append('region', regionFilter);
      if (intentFilter) params.append('intent', intentFilter);

      const url = `/api/v1/queues${params.toString() ? `?${params.toString()}` : ''}`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to load queue feeds`);
      const data = await res.json();
      setQueues(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching operational queues');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchQueues();
  }, [token, regionFilter, intentFilter]);

  const currentList = queues ? queues[activeTab] || [] : [];

  const filteredList = currentList.filter((t) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      t.ref.toLowerCase().includes(q) ||
      t.title.toLowerCase().includes(q) ||
      t.tboh.toLowerCase().includes(q) ||
      (t.region && t.region.toLowerCase().includes(q))
    );
  });

  const tabLabels = [
    { key: 'triage', label: 'Triage', icon: Inbox, count: queues?.triage?.length ?? 0 },
    { key: 'my_queue', label: 'My Queue', icon: UserCheck, count: queues?.my_queue?.length ?? 0 },
    { key: 'by_region', label: 'By Region', icon: Globe, count: queues?.by_region?.length ?? 0 },
    { key: 'by_intent', label: 'By Intent', icon: Tag, count: queues?.by_intent?.length ?? 0 },
    { key: 'linked_cases', label: 'Linked Cases', icon: Link2, count: queues?.linked_cases?.length ?? 0 },
    { key: 'escalation', label: 'Escalations', icon: ShieldAlert, count: queues?.escalation?.length ?? 0 },
  ] as const;

  return (
    <div className="space-y-4">
      {/* T8: Real-time Changes Banner */}
      {changeCount > 0 && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-blue-600" />
              <div>
                <p className="text-sm font-semibold text-blue-900">
                  {changeCount} {changeCount === 1 ? 'ticket' : 'tickets'} updated
                </p>
                <p className="text-xs text-blue-700">
                  New changes detected. Refresh to see updates.
                </p>
              </div>
            </div>
            <button
              onClick={() => {
                acknowledgeChanges();
                void fetchQueues();
              }}
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 transition"
            >
              Refresh Now
            </button>
          </div>
        </div>
      )}

      {/* Top Header & Controls */}
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Operational Queues</h2>
            <p className="text-xs text-slate-500">
              Deterministic routing feeds prioritized by trip clock & operational urgency (Urgent &gt; High &gt; Normal &gt; Low).
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => void fetchQueues()}
              title="Refresh queue feeds"
              className="rounded-lg border border-slate-300 p-2 text-slate-600 hover:bg-slate-50"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* 5 Queue Tabs (OT08) */}
        <div className="flex overflow-x-auto border-b border-slate-200 gap-1.5 sm:gap-2 pb-0.5">
          {tabLabels.map(({ key, label, icon: Icon, count }) => {
            const isActive = activeTab === key;
            return (
              <button
                key={key}
                onClick={() => setActiveTab(key)}
                className={`inline-flex shrink-0 items-center gap-2 border-b-2 px-3 py-2 text-xs font-semibold transition ${
                  isActive
                    ? 'border-blue-600 text-blue-700'
                    : 'border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-700'
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? 'text-blue-600' : 'text-slate-400'}`} />
                <span>{label}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                    isActive ? 'bg-blue-100 text-blue-800' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Search & Quick Filters */}
        <div className="flex flex-col gap-3 pt-1 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search ref, title, TBOH, region..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-xs focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {activeTab === 'by_region' && (
              <div className="flex items-center gap-1.5 text-xs text-slate-600">
                <Filter className="h-3.5 w-3.5 text-slate-400" />
                <select
                  value={regionFilter}
                  onChange={(e) => setRegionFilter(e.target.value)}
                  className="rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Regions</option>
                  <option value="South-East Asia">South-East Asia</option>
                  <option value="Europe">Europe</option>
                  <option value="Americas">Americas</option>
                  <option value="Middle East">Middle East</option>
                </select>
              </div>
            )}

            {activeTab === 'by_intent' && (
              <div className="flex items-center gap-1.5 text-xs text-slate-600">
                <Filter className="h-3.5 w-3.5 text-slate-400" />
                <select
                  value={intentFilter}
                  onChange={(e) => setIntentFilter(e.target.value)}
                  className="rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Intents</option>
                  <option value="refund">Refund</option>
                  <option value="cancellation">Cancellation</option>
                  <option value="amendment">Amendment</option>
                  <option value="voucher_confirmation">Voucher Confirmation</option>
                  <option value="payment_issue">Payment Issue</option>
                  <option value="inventory_sync">Inventory Sync</option>
                  <option value="supplier_issue">Supplier Issue</option>
                  <option value="check_in_issue">Check-in Issue</option>
                  <option value="special_request">Special Request</option>
                  <option value="other">Other</option>
                </select>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Queue Content List */}
      {loading ? (
        <div className="flex justify-center rounded-xl border border-slate-200 bg-white p-12">
          <LoadingSpinner label={`Loading ${activeTab.replace(/_/g, ' ')}...`} />
        </div>
      ) : error ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
          {error}
        </div>
      ) : filteredList.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12">
          <EmptyState
            title={`No tickets in ${activeTab.replace(/_/g, ' ')}`}
            description="All tickets in this queue have been triaged or resolved."
            actionText={onNewTicketClick ? 'Create ticket' : undefined}
            onAction={onNewTicketClick}
          />
        </div>
      ) : (
        <div className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          {filteredList.map((ticket) => (
            <div
              key={ticket.id}
              onClick={() => onSelectTicket(ticket.id)}
              className="group flex cursor-pointer flex-col gap-3 p-4 transition hover:bg-blue-50/50 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
                  <span className="font-mono text-sm font-bold text-blue-700 group-hover:underline">
                    {ticket.ref}
                  </span>
                  <StatusBadge status={ticket.status} size="sm" />
                  <span
                    className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                      ticket.priority === 'urgent'
                        ? 'bg-rose-100 text-rose-800'
                        : ticket.priority === 'high'
                        ? 'bg-amber-100 text-amber-800'
                        : ticket.priority === 'normal'
                        ? 'bg-blue-100 text-blue-800'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {ticket.priority}
                  </span>
                  <span className="text-xs font-medium capitalize text-slate-600">
                    {ticket.intent.replace(/_/g, ' ')}
                  </span>
                  {ticket.sla_state && (
                    <SlaBadge
                      state={ticket.sla_state}
                      timeRemainingMinutes={ticket.sla_time_remaining_minutes}
                    />
                  )}
                </div>
                <h4 className="text-sm font-semibold text-slate-900 group-hover:text-blue-900">
                  {ticket.title}
                </h4>
                <p className="line-clamp-1 text-xs text-slate-500">{ticket.description}</p>
                {(ticket.check_in_at || ticket.lcd_at) && (
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    {ticket.check_in_at && (
                      <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-700 border border-slate-200">
                        <Calendar className="h-3 w-3 text-blue-600" />
                        Check-in: {new Date(ticket.check_in_at).toLocaleDateString()}
                      </span>
                    )}
                    {ticket.lcd_at && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-800 border border-amber-200">
                        <Calendar className="h-3 w-3 text-amber-600" />
                        LCD: {new Date(ticket.lcd_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between sm:justify-end gap-4 text-xs text-slate-500 sm:text-right pt-2 sm:pt-0 border-t border-slate-100 sm:border-0 shrink-0">
                <div>
                  <div className="flex items-center sm:justify-end gap-1 font-mono text-[11px] text-slate-700">
                    <span>{ticket.tboh}</span>
                    <span className="text-slate-400">•</span>
                    <span>{ticket.region}</span>
                  </div>
                  <div className="mt-0.5 flex items-center sm:justify-end gap-1.5 text-[11px] text-slate-500">
                    <User className="h-3 w-3 text-slate-400" />
                    <span>{(ticket as any).owner_name || 'Unassigned'}</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
