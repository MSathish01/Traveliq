import React, { useState, useEffect } from 'react';
import {
  Download,
  FileSpreadsheet,
  Archive,
  Search,
  RefreshCw,
  CheckCircle2,
  Layers,
  Database,
} from 'lucide-react';

interface ReportsViewProps {
  token: string;
  userRole?: string;
  onSelectTicket?: (ticketId: string) => void;
}

interface ArchivedTicketResult {
  archive_id: string;
  ticket_id: string;
  ref: string;
  tboh: string;
  archived_at: string;
  payload: {
    ticket: {
      id: string;
      ref: string;
      tboh: string;
      title: string;
      priority: string;
      status: string;
      region: string;
      created_at: string | null;
      closed_at: string | null;
    };
    timeline?: Array<{ type: string; summary: string; created_at: string | null }>;
    side_conversations?: Array<{ id: string; kind: string; subject: string; status: string }>;
  };
}

export const ReportsView: React.FC<ReportsViewProps> = ({
  token,
  userRole,
  onSelectTicket: _onSelectTicket,
}) => {
  // Export filters
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [regionFilter, setRegionFilter] = useState('');
  const [intentFilter, setIntentFilter] = useState('');

  const [matchingCount, setMatchingCount] = useState<number | null>(null);
  const [loadingCount, setLoadingCount] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportNotice, setExportNotice] = useState<string | null>(null);

  // Archive search & retention job
  const [archiveSearchTboh, setArchiveSearchTboh] = useState('');
  const [searchingArchive, setSearchingArchive] = useState(false);
  const [archivedResults, setArchivedResults] = useState<ArchivedTicketResult[]>([]);
  const [expandedArchiveId, setExpandedArchiveId] = useState<string | null>(null);
  const [runningArchive, setRunningArchive] = useState(false);
  const [archiveJobResult, setArchiveJobResult] = useState<string | null>(null);

  const fetchCount = async () => {
    try {
      setLoadingCount(true);
      const params = new URLSearchParams();
      if (statusFilter) params.append('status', statusFilter);
      if (priorityFilter) params.append('priority', priorityFilter);
      if (regionFilter) params.append('region', regionFilter);
      if (intentFilter) params.append('intent', intentFilter);

      const res = await fetch(`/api/v1/data/export/count?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const json = await res.json();
        setMatchingCount(json.count);
      }
    } catch {
      // Non-critical background count
    } finally {
      setLoadingCount(false);
    }
  };

  useEffect(() => {
    void fetchCount();
  }, [statusFilter, priorityFilter, regionFilter, intentFilter, token]);

  const handleExport = async () => {
    try {
      setExporting(true);
      setExportNotice(null);
      const params = new URLSearchParams();
      if (statusFilter) params.append('status', statusFilter);
      if (priorityFilter) params.append('priority', priorityFilter);
      if (regionFilter) params.append('region', regionFilter);
      if (intentFilter) params.append('intent', intentFilter);
      params.append('format', 'csv');

      const url = `/api/v1/data/export?${params.toString()}`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Export request failed');

      const blob = await res.blob();
      const downloadUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = downloadUrl;
      a.download = `opsdesk_tickets_export_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(downloadUrl);

      setExportNotice(
        `Successfully exported ${matchingCount ?? 'all'} matching tickets via streaming keyset paging (OT17).`
      );
    } catch (err) {
      setExportNotice(err instanceof Error ? err.message : 'Export failed');
    } finally {
      setExporting(false);
    }
  };

  const handleSearchArchive = async () => {
    if (!archiveSearchTboh.trim()) return;
    try {
      setSearchingArchive(true);
      const res = await fetch(
        `/api/v1/data/archive/search?tboh=${encodeURIComponent(archiveSearchTboh.trim())}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (res.ok) {
        const json = await res.json();
        setArchivedResults(json.items || []);
      }
    } catch {
      // Ignored
    } finally {
      setSearchingArchive(false);
    }
  };

  const handleRunRetentionJob = async () => {
    try {
      setRunningArchive(true);
      setArchiveJobResult(null);
      const res = await fetch('/api/v1/data/archive/run', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ retention_days: 90 }),
      });
      if (!res.ok) throw new Error('Retention job failed');
      const json = await res.json();
      setArchiveJobResult(
        `Retention archival job completed: ${json.archived_count} closed tickets older than ${json.retention_days} days moved to archive.`
      );
    } catch (err) {
      setArchiveJobResult(err instanceof Error ? err.message : 'Retention run failed');
    } finally {
      setRunningArchive(false);
    }
  };

  return (
    <div className="space-y-6" data-testid="reports-view">
      {/* Top Banner */}
      <div>
        <h2 className="text-xl font-bold text-slate-900">Reports, Data Export &amp; Archival</h2>
        <p className="text-xs text-slate-500">
          Streaming CSV exports with keyset pagination, zero row cap, and searchable 90-day retention archive (OT17).
        </p>
      </div>

      {/* Main Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left Column: Streaming Export Configurator */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <FileSpreadsheet className="h-5 w-5 text-emerald-600" />
                <h3 className="font-bold text-slate-800 text-sm">Streaming Ticket Export (OT17)</h3>
              </div>
              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                No Row Cap
              </span>
            </div>

            {/* Filter Controls */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="w-full rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Statuses</option>
                  <option value="new">New</option>
                  <option value="open">Open</option>
                  <option value="pending">Pending</option>
                  <option value="escalated">Escalated</option>
                  <option value="resolved">Resolved</option>
                  <option value="closed">Closed</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Priority</label>
                <select
                  value={priorityFilter}
                  onChange={(e) => setPriorityFilter(e.target.value)}
                  className="w-full rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Priorities</option>
                  <option value="urgent">Urgent</option>
                  <option value="high">High</option>
                  <option value="normal">Normal</option>
                  <option value="low">Low</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Region</label>
                <select
                  value={regionFilter}
                  onChange={(e) => setRegionFilter(e.target.value)}
                  className="w-full rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Regions</option>
                  <option value="South-East Asia">South-East Asia</option>
                  <option value="Europe">Europe</option>
                  <option value="Americas">Americas</option>
                  <option value="Middle East">Middle East</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Intent</label>
                <select
                  value={intentFilter}
                  onChange={(e) => setIntentFilter(e.target.value)}
                  className="w-full rounded border border-slate-300 py-1 px-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">All Intents</option>
                  <option value="refund">Refund</option>
                  <option value="cancellation">Cancellation</option>
                  <option value="amendment">Amendment</option>
                  <option value="voucher_confirmation">Voucher Confirmation</option>
                  <option value="payment_issue">Payment Issue</option>
                  <option value="inventory_sync">Inventory Sync</option>
                  <option value="supplier_issue">Supplier Issue</option>
                  <option value="special_request">Special Request</option>
                  <option value="other">Other</option>
                </select>
              </div>
            </div>

            {/* Row Count Match Indicator */}
            <div className="flex items-center justify-between rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
              <div className="flex items-center gap-2">
                <Database className="h-4 w-4 text-slate-500" />
                <span>
                  Exact database count for selected filters:{' '}
                  <strong className="text-slate-900 font-mono">
                    {loadingCount ? 'Counting...' : (matchingCount ?? '0')}
                  </strong>{' '}
                  tickets
                </span>
              </div>
              <button
                onClick={fetchCount}
                className="text-slate-400 hover:text-slate-700"
                title="Refresh count"
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </button>
            </div>

            {exportNotice && (
              <div className="rounded-lg border border-blue-200 bg-blue-50 p-3 text-xs text-blue-800 flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-blue-600 flex-shrink-0" />
                <span>{exportNotice}</span>
              </div>
            )}

            {/* Export Action */}
            <div className="flex justify-end pt-2">
              <button
                onClick={handleExport}
                disabled={exporting || matchingCount === 0}
                className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow hover:bg-emerald-700 disabled:opacity-50"
              >
                <Download className="h-4 w-4" />
                {exporting ? 'Streaming Export...' : `Export ${matchingCount ?? ''} Tickets (CSV)`}
              </button>
            </div>
          </div>

          {/* Retention & Scaling Note */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
            <h4 className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
              <Layers className="h-4 w-4 text-blue-600" />
              Scale &amp; Retention Guarantee (docs/scaling.md)
            </h4>
            <p className="text-[11px] text-slate-600 leading-relaxed">
              Unlike typical UX interfaces that cap output at 3,000 rows, OpsDesk streams directly from SQLite (and production PostgreSQL read replicas) using keyset paging on <code className="bg-slate-100 px-1 py-0.5 rounded text-slate-800 font-mono">Ticket.id &gt; last_id</code>. Memory footprint remains constant O(1) regardless of export volume.
            </p>
          </div>
        </div>

        {/* Right Column: Searchable 90-Day Retention Archive */}
        <div className="lg:col-span-1 space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Archive className="h-5 w-5 text-amber-600" />
                <h3 className="font-bold text-slate-800 text-sm">Archived Tickets (TBOH Search)</h3>
              </div>
              <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                90-Day Stance
              </span>
            </div>

            <p className="text-[11px] text-slate-500 leading-relaxed">
              Closed tickets older than 90 days are archived nightly to keep operational queues fast. Archived records remain 100% searchable by TBOH.
            </p>

            {/* TBOH Search Box */}
            <div className="flex items-center gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                <input
                  type="text"
                  value={archiveSearchTboh}
                  onChange={(e) => setArchiveSearchTboh(e.target.value)}
                  placeholder="e.g. TBOH-300412"
                  className="w-full rounded border border-slate-300 pl-8 pr-2 py-1.5 text-xs font-mono focus:border-blue-500 focus:outline-none"
                />
              </div>
              <button
                onClick={handleSearchArchive}
                disabled={searchingArchive || !archiveSearchTboh.trim()}
                className="rounded bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
              >
                {searchingArchive ? '...' : 'Search'}
              </button>
            </div>

            {/* Search Results */}
            {archivedResults.length > 0 ? (
              <div className="space-y-2 pt-1 max-h-80 overflow-y-auto">
                {archivedResults.map((item) => {
                  const isExpanded = expandedArchiveId === item.archive_id;
                  const t = item.payload.ticket;
                  return (
                    <div
                      key={item.archive_id}
                      className="rounded-lg border border-amber-200 bg-amber-50/40 p-2.5 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-bold text-slate-800">{item.ref}</span>
                        <span className="rounded bg-slate-200 px-1.5 py-0.2 text-[9px] font-bold uppercase text-slate-700">
                          {t.status}
                        </span>
                      </div>
                      <p className="line-clamp-1 text-[11px] text-slate-700 font-medium">{t.title}</p>
                      <div className="flex items-center justify-between text-[10px] text-slate-500">
                        <span>TBOH: {item.tboh}</span>
                        <button
                          onClick={() =>
                            setExpandedArchiveId(isExpanded ? null : item.archive_id)
                          }
                          className="font-semibold text-amber-800 underline"
                        >
                          {isExpanded ? 'Hide Payload' : 'View Snapshot'}
                        </button>
                      </div>

                      {isExpanded && (
                        <div className="mt-2 rounded border border-amber-300 bg-white p-2 text-[10px] space-y-1">
                          <p className="font-semibold text-slate-700">Archived Snapshot Payload:</p>
                          <div className="text-slate-600">
                            <span>Region: {t.region}</span> • <span>Priority: {t.priority}</span>
                          </div>
                          {item.payload.timeline && (
                            <p className="text-slate-500">
                              Timeline Events: {item.payload.timeline.length}
                            </p>
                          )}
                          {item.payload.side_conversations && (
                            <p className="text-slate-500">
                              Side Conversations: {item.payload.side_conversations.length}
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : archiveSearchTboh && !searchingArchive ? (
              <p className="text-center py-4 text-xs text-slate-400">
                No archived tickets matching this TBOH.
              </p>
            ) : null}

            {/* Run Retention Archive Job (Admin/Lead) */}
            {['lead', 'admin'].includes(userRole || '') && (
              <div className="pt-3 border-t border-slate-100 space-y-2">
                <button
                  onClick={handleRunRetentionJob}
                  disabled={runningArchive}
                  className="w-full rounded border border-slate-300 bg-slate-50 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                >
                  {runningArchive ? 'Running Archival...' : 'Run 90-Day Retention Job'}
                </button>
                {archiveJobResult && (
                  <p className="text-[10px] text-emerald-700 bg-emerald-50 p-2 rounded border border-emerald-200">
                    {archiveJobResult}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
