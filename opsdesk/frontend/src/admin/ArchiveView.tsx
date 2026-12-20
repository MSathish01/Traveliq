import React, { useState, useEffect } from 'react';
import { Archive, Info, Play, Search, BarChart2, Shield } from 'lucide-react';
import { LoadingSpinner } from '../foundation/LoadingSpinner';

interface ArchiveStats {
  total_archived: number;
  oldest_archived: string | null;
  newest_archived: string | null;
  by_status: Record<string, number>;
}

interface ArchiveConfig {
  archive_after_days: number;
  description: string;
}

interface RunResult {
  archived_count: number;
  dry_run: boolean;
  threshold_days: number;
  cutoff_date: string;
  ticket_refs: string[];
  message: string;
}

interface ArchivedTicket {
  id: string;
  ref: string;
  tboh: string;
  title: string;
  status: string;
  priority: string;
  intent: string;
  region: string;
  closed_at: string | null;
  archived_at: string | null;
}

interface ArchiveViewProps {
  token: string;
}

export const ArchiveView: React.FC<ArchiveViewProps> = ({ token }) => {
  const [stats, setStats] = useState<ArchiveStats | null>(null);
  const [config, setConfig] = useState<ArchiveConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [runResult, setRunResult] = useState<RunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<ArchivedTicket[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statsRes, configRes] = await Promise.all([
        fetch('/api/v1/archive/stats', { headers }),
        fetch('/api/v1/archive/config', { headers }),
      ]);
      if (statsRes.ok) setStats(await statsRes.json());
      if (configRes.ok) setConfig(await configRes.json());
    } catch {
      setError('Failed to load archive data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void fetchData(); }, [token]);

  const handleRunArchive = async (dryRun: boolean) => {
    setRunning(true);
    setRunResult(null);
    setError(null);
    try {
      const res = await fetch(
        `/api/v1/archive/run?dry_run=${dryRun}`,
        { method: 'POST', headers }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: RunResult = await res.json();
      setRunResult(data);
      if (!dryRun) void fetchData(); // refresh stats after real run
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Archive run failed.');
    } finally {
      setRunning(false);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearching(true);
    setSearchResults(null);
    try {
      const res = await fetch(
        `/api/v1/archive/search?q=${encodeURIComponent(searchQuery)}`,
        { headers }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setSearchResults(await res.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Search failed.');
    } finally {
      setSearching(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center p-12">
        <LoadingSpinner label="Loading archive data…" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Archive className="h-6 w-6 text-slate-700" />
        <div>
          <h2 className="text-xl font-bold text-slate-900">Archive Management</h2>
          <p className="text-xs text-slate-500">
            Closed tickets older than {config?.archive_after_days ?? 90} days are eligible
            for archival. Nothing is deleted — archived tickets remain searchable.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Total Archived
          </p>
          <p className="mt-1 text-3xl font-bold text-slate-900">
            {stats?.total_archived ?? 0}
          </p>
          <p className="mt-1 text-xs text-slate-500">tickets</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Retention Threshold
          </p>
          <p className="mt-1 text-3xl font-bold text-slate-900">
            {config?.archive_after_days ?? 90}
          </p>
          <p className="mt-1 text-xs text-slate-500">days after close</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Oldest Archive
          </p>
          <p className="mt-1 text-sm font-semibold text-slate-900">
            {stats?.oldest_archived
              ? new Date(stats.oldest_archived).toLocaleDateString()
              : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Newest: {stats?.newest_archived
              ? new Date(stats.newest_archived).toLocaleDateString()
              : '—'}
          </p>
        </div>
      </div>

      {/* Run Archive */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <Play className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-bold text-slate-900">Run Archive Job</h3>
          <span className="ml-auto flex items-center gap-1 text-xs text-slate-500">
            <Shield className="h-3.5 w-3.5" /> Admin / Lead only
          </span>
        </div>

        <div className="rounded-lg bg-blue-50 border border-blue-200 p-3 mb-4 text-xs text-blue-800">
          <div className="flex items-start gap-2">
            <Info className="h-4 w-4 flex-shrink-0 mt-0.5 text-blue-600" />
            <div>
              <strong>Recommendation:</strong> Run the Preview (dry run) first to see how many
              tickets qualify, then run Archive Now to commit.
              Archived tickets leave hot queues but remain searchable below.
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => void handleRunArchive(true)}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {running ? <LoadingSpinner size="sm" /> : <BarChart2 className="h-4 w-4" />}
            Preview (dry run)
          </button>

          <button
            onClick={() => void handleRunArchive(false)}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {running ? <LoadingSpinner size="sm" /> : <Archive className="h-4 w-4" />}
            Run Archive Now
          </button>
        </div>

        {/* Result */}
        {runResult && (
          <div className={`mt-4 rounded-lg border p-4 ${
            runResult.dry_run
              ? 'border-amber-200 bg-amber-50'
              : 'border-green-200 bg-green-50'
          }`}>
            <p className={`text-sm font-semibold ${
              runResult.dry_run ? 'text-amber-900' : 'text-green-900'
            }`}>
              {runResult.dry_run ? '📋 Dry Run Result' : '✅ Archive Complete'}
            </p>
            <p className="mt-1 text-sm text-slate-700">{runResult.message}</p>
            <div className="mt-2 grid grid-cols-2 gap-x-6 text-xs text-slate-600">
              <span>Threshold: {runResult.threshold_days} days</span>
              <span>Cutoff date: {new Date(runResult.cutoff_date).toLocaleDateString()}</span>
            </div>
            {runResult.ticket_refs.length > 0 && (
              <details className="mt-2 text-xs text-slate-600">
                <summary className="cursor-pointer font-medium text-slate-700">
                  Show ticket refs ({runResult.ticket_refs.length})
                </summary>
                <ul className="mt-1 max-h-32 overflow-y-auto space-y-0.5 font-mono">
                  {runResult.ticket_refs.map(ref => (
                    <li key={ref}>{ref}</li>
                  ))}
                </ul>
              </details>
            )}
          </div>
        )}
      </div>

      {/* Search Archived Tickets */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <Search className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-bold text-slate-900">Search Archived Tickets</h3>
        </div>
        <p className="mb-3 text-xs text-slate-500">
          Search by TBOH reference, ticket ref (e.g. OPS-123), or title keywords.
        </p>

        <div className="flex gap-2">
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && void handleSearch()}
            placeholder="e.g. TBOH-800001 or OPS-OLD-001"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            onClick={() => void handleSearch()}
            disabled={searching || !searchQuery.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-800 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-900 disabled:opacity-50"
          >
            {searching ? <LoadingSpinner size="sm" /> : <Search className="h-4 w-4" />}
            Search
          </button>
        </div>

        {/* Search Results */}
        {searchResults !== null && (
          <div className="mt-4">
            {searchResults.length === 0 ? (
              <p className="text-sm text-slate-500">No archived tickets found for "{searchQuery}".</p>
            ) : (
              <div className="space-y-2">
                <p className="text-xs font-medium text-slate-600">
                  {searchResults.length} archived ticket(s) found:
                </p>
                {searchResults.map(t => (
                  <div
                    key={t.id}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono font-bold text-slate-800">{t.ref}</span>
                      <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                        {t.tboh}
                      </span>
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                        archived
                      </span>
                    </div>
                    <p className="mt-1 font-medium text-slate-900">{t.title}</p>
                    <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-500">
                      <span>Intent: {t.intent}</span>
                      <span>Region: {t.region}</span>
                      <span>Priority: {t.priority}</span>
                      {t.closed_at && (
                        <span>Closed: {new Date(t.closed_at).toLocaleDateString()}</span>
                      )}
                      {t.archived_at && (
                        <span>Archived: {new Date(t.archived_at).toLocaleDateString()}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Policy Info */}
      <div className="rounded-xl border border-blue-100 bg-blue-50 p-5">
        <p className="text-xs font-semibold uppercase tracking-wide text-blue-800 mb-2">
          Retention Policy Summary
        </p>
        <ul className="space-y-1 text-xs text-blue-900 list-disc list-inside">
          <li>Only <strong>closed</strong> tickets older than {config?.archive_after_days ?? 90} days are eligible.</li>
          <li>Archived tickets are <strong>excluded from active queues</strong> automatically.</li>
          <li>Archived tickets remain <strong>searchable and exportable</strong> for staff.</li>
          <li>Requesters <strong>cannot see</strong> archived tickets.</li>
          <li><strong>Nothing is deleted</strong> in this demo — only flagged.</li>
          <li>See <code className="bg-blue-100 px-1 rounded">docs/RETENTION.md</code> for the full production policy.</li>
        </ul>
      </div>
    </div>
  );
};
