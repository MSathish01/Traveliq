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
            className="rounded-lg border border-slate-300 p-2 text-slate-600 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            onClick={onNewTicketClick}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-700 px-3 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-800"
          >
            <Plus className="h-4 w-4" />
            New ticket
          </button>
        </div>
      </div>

      {/* List / States */}
      {loading ? (
        <div className="flex justify-center rounded-xl border border-slate-200 bg-white p-12">
          <LoadingSpinner label="Loading tickets..." />
        </div>
      ) : error ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
          {error}
        </div>
      ) : filteredTickets.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12">
          <EmptyState
            title="No tickets found"
            description="Create your first context-rich operational ticket with check-in, LCD, and auto-suggested intent."
            actionText="Create new ticket"
            onAction={onNewTicketClick}
          />
        </div>
      ) : (
        <div className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          {filteredTickets.map((ticket) => (
            <div
              key={ticket.id}
              onClick={() => onSelectTicket(ticket.id)}
              className="group flex cursor-pointer flex-col gap-3 p-4 transition hover:bg-blue-50/50 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2.5">
                  <span className="font-mono text-sm font-bold text-blue-700 group-hover:underline">
                    {ticket.ref}
                  </span>
                  <StatusBadge status={ticket.status} size="sm" />
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-slate-600">
                    {ticket.priority}
                  </span>
                  <span className="text-xs font-medium capitalize text-slate-500">
                    {ticket.intent.replace(/_/g, ' ')}
                  </span>
                </div>
                <h4 className="text-sm font-semibold text-slate-900 group-hover:text-blue-900">
                  {ticket.title}
                </h4>
                <p className="line-clamp-1 text-xs text-slate-500">{ticket.description}</p>
              </div>

              <div className="flex items-center gap-4 text-xs text-slate-500 sm:text-right">
                <div>
                  <span className="font-mono text-[11px] font-medium text-slate-700">
                    {ticket.tboh}
                  </span>
                  <p className="text-[11px] text-slate-400">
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
