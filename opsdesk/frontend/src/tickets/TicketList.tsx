import React, { useState, useEffect } from 'react';
import { StatusBadge } from '../foundation/StatusBadge';
import { LoadingSpinner } from '../foundation/LoadingSpinner';
import { EmptyState } from '../foundation/EmptyState';
import { TicketData } from './TicketDetailView';
import { Plus, RefreshCw, Search, Filter, Bell } from 'lucide-react';
import { useTicketChanges } from '../hooks/useTicketChanges';

interface TicketListProps {
  token: string;
  userRole?: string;
  onSelectTicket: (ticketId: string) => void;
  onNewTicketClick: () => void;
}

export const TicketList: React.FC<TicketListProps> = ({
  token,
  onSelectTicket,
  onNewTicketClick,
}) => {
  const [tickets, setTickets] = useState<TicketData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const { changeCount, acknowledgeChanges } = useTicketChanges(token, 4000);

  const fetchTickets = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch('/api/v1/tickets', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to load tickets`);
      const data = await res.json();
      setTickets(Array.isArray(data) ? data : data?.tickets || data?.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch tickets');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchTickets();
  }, [token]);

  const safeTickets = Array.isArray(tickets) ? tickets : [];
  const filteredTickets = safeTickets.filter((t) => {
    const matchesSearch =
      t.ref.toLowerCase().includes(search.toLowerCase()) ||
      t.title.toLowerCase().includes(search.toLowerCase()) ||
      t.tboh.toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === 'all' || t.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-4">
      {changeCount > 0 && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-3.5 shadow-sm flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-blue-900 font-semibold">
            <Bell className="h-4 w-4 text-blue-600" />
            <span>
              {changeCount} {changeCount === 1 ? 'ticket' : 'tickets'} updated in real time
            </span>
          </div>
          <button
            type="button"
            onClick={() => {
              acknowledgeChanges();
              void fetchTickets();
            }}
            className="rounded-md bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
          >
            Refresh Now
          </button>
        </div>
      )}
      {/* Controls */}
      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search ref, title, TBOH..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center gap-1.5 text-xs text-slate-600">
            <Filter className="h-3.5 w-3.5 text-slate-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded border border-slate-300 py-1.5 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="all">All statuses</option>
              <option value="new">New</option>
              <option value="open">Open</option>
              <option value="pending">Pending</option>
              <option value="escalated">Escalated</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </select>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => void fetchTickets()}
            title="Refresh tickets"
            className="ops-btn-secondary px-2.5"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            onClick={onNewTicketClick}
            className="ops-btn-primary"
          >
            <Plus className="h-4 w-4" />
            New ticket
          </button>
        </div>
      </div>

      {/* List / States */}
      {loading ? (
        <div className="flex justify-center ops-card p-12">
          <LoadingSpinner label="Loading tickets..." />
        </div>
      ) : error ? (
        <div className="rounded-panel border border-app-border bg-semantic-danger-bg p-6 text-sm text-semantic-danger-text">
          {error}
        </div>
      ) : filteredTickets.length === 0 ? (
        <div className="ops-card p-8">
          <EmptyState
            title="No tickets found"
            description="Create your first context-rich operational ticket with check-in, LCD, and auto-suggested intent."
            actionText="Create new ticket"
            onAction={onNewTicketClick}
          />
        </div>
      ) : (
        <div className="divide-y divide-app-border overflow-hidden ops-card">
          {filteredTickets.map((ticket) => (
            <div
              key={ticket.id}
              onClick={() => onSelectTicket(ticket.id)}
              className="group flex cursor-pointer flex-col gap-3 px-4 py-3 transition hover:bg-app-bg sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-medium text-ink-muted tabular-nums">
                    {ticket.ref}
                  </span>
                  <h4 className="text-sm font-medium text-ink-primary group-hover:text-accent transition-colors">
                    {ticket.title}
                  </h4>
                </div>
                <div className="flex flex-wrap items-center gap-2 text-xs text-ink-secondary">
                  <span className="line-clamp-1 max-w-xl">{ticket.description}</span>
                  <span className="text-ink-muted">&middot;</span>
                  <span className="capitalize text-ink-muted">
                    {ticket.intent.replace(/_/g, ' ')}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2 pt-0.5">
                  <StatusBadge status={ticket.status} size="sm" />
                  <span className="rounded-control bg-semantic-neutral-bg px-2 py-0.5 text-xs font-medium capitalize text-semantic-neutral-text">
                    {ticket.priority}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-4 text-xs text-ink-secondary sm:text-right shrink-0 tabular-nums">
                <div>
                  <span className="font-mono text-xs font-medium text-ink-primary">
                    {ticket.tboh}
                  </span>
                  <p className="text-xs text-ink-muted">
                    {new Date(ticket.created_at).toLocaleDateString()}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
