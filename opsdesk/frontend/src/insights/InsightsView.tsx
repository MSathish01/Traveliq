import React, { useState, useEffect } from 'react';
import {
  BarChart3,
  TrendingUp,
  TrendingDown,
  Building2,
  ExternalLink,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  Edit2,
  Check,
  X,
} from 'lucide-react';
import { LoadingSpinner } from '../foundation/LoadingSpinner';

interface SampleTicket {
  id: string;
  ref: string;
  title: string;
  tboh: string;
  priority: string;
  status: string;
  created_at: string | null;
}

interface ThemeInsight {
  id: string;
  name: string;
  count_this_week: number;
  count_last_week: number;
  percent_change: number;
  distinct_agencies_affected: number;
  product_or_bug_link: string | null;
  sample_tickets: SampleTicket[];
}

interface InsightsData {
  themes: ThemeInsight[];
  total_tickets_this_week: number;
  total_tickets_last_week: number;
  window_start: string;
  window_end: string;
}

interface InsightsViewProps {
  token: string;
  onSelectTicket?: (ticketId: string) => void;
}

export const InsightsView: React.FC<InsightsViewProps> = ({
  token,
  onSelectTicket,
}) => {
  const [data, setData] = useState<InsightsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedThemes, setExpandedThemes] = useState<Record<string, boolean>>({});
  const [editingThemeId, setEditingThemeId] = useState<string | null>(null);
  const [linkInput, setLinkInput] = useState('');
  const [savingLink, setSavingLink] = useState(false);

  const fetchInsights = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch('/api/v1/insights/themes', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to load insights`);
      const json = await res.json();
      setData(json);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching theme insights');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchInsights();
  }, [token]);

  const toggleExpand = (themeId: string) => {
    setExpandedThemes((prev) => ({
      ...prev,
      [themeId]: !prev[themeId],
    }));
  };

  const handleStartEdit = (theme: ThemeInsight) => {
    setEditingThemeId(theme.id);
    setLinkInput(theme.product_or_bug_link || '');
  };

  const handleSaveLink = async (themeId: string) => {
    try {
      setSavingLink(true);
      const res = await fetch(`/api/v1/insights/themes/${themeId}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ product_or_bug_link: linkInput.trim() || null }),
      });
      if (!res.ok) throw new Error('Failed to update product link');
      const updated = await res.json();
      setData((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          themes: prev.themes.map((t) =>
            t.id === themeId ? { ...t, product_or_bug_link: updated.product_or_bug_link } : t
          ),
        };
      });
      setEditingThemeId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save product link');
    } finally {
      setSavingLink(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center rounded-xl border border-slate-200 bg-white p-12 shadow-sm">
        <LoadingSpinner label="Aggregating weekly theme insights..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        <p className="font-semibold">Unable to load insights</p>
        <p className="mt-1 text-xs">{error}</p>
        <button
          onClick={fetchInsights}
          className="mt-3 rounded bg-rose-600 px-3 py-1 text-xs font-semibold text-white hover:bg-rose-700"
        >
          Retry
        </button>
      </div>
    );
  }

  const themes = data?.themes || [];

  return (
    <div className="space-y-6" data-testid="insights-view">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Themes &amp; Operational Insights</h2>
          <p className="text-xs text-slate-500">
            Automated theme extraction, week-over-week trends, agency impact, and product backlog links (OT16).
          </p>
        </div>
        <button
          onClick={fetchInsights}
          title="Refresh insights"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {/* Week Summary KPI Cards */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <span className="text-xs font-medium text-slate-500">This Week Total</span>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {data?.total_tickets_this_week ?? 0}
          </p>
          <p className="mt-0.5 text-[11px] text-slate-400">Total theme-tagged tickets</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <span className="text-xs font-medium text-slate-500">Last Week Total</span>
          <p className="mt-1 text-2xl font-bold text-slate-700">
            {data?.total_tickets_last_week ?? 0}
          </p>
          <p className="mt-0.5 text-[11px] text-slate-400">Prior 7-day period</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm col-span-2 sm:col-span-1">
          <span className="text-xs font-medium text-slate-500">Active Themes Monitored</span>
          <p className="mt-1 text-2xl font-bold text-blue-700">{themes.length}</p>
          <p className="mt-0.5 text-[11px] text-slate-400">Across 8 core categories</p>
        </div>
      </div>

      {/* Themes List / Breakdown Table */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        <div className="border-b border-slate-200 bg-slate-50/70 px-5 py-3.5">
          <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-blue-600" />
            Top Recurring Themes (Week-over-Week Comparison)
          </h3>
        </div>

        <div className="divide-y divide-slate-100">
          {themes.map((theme) => {
            const isExpanded = Boolean(expandedThemes[theme.id]);
            const isEditing = editingThemeId === theme.id;
            const isTrendingUp = theme.count_this_week > theme.count_last_week;

            return (
              <div key={theme.id} className="p-4 transition hover:bg-slate-50/50">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  {/* Theme Info */}
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm capitalize text-slate-900">
                        {theme.name}
                      </span>
                      {theme.percent_change !== 0 && (
                        <span
                          className={`inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 text-[10px] font-bold ${
                            isTrendingUp
                              ? 'bg-rose-100 text-rose-800'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {isTrendingUp ? (
                            <TrendingUp className="h-3 w-3" />
                          ) : (
                            <TrendingDown className="h-3 w-3" />
                          )}
                          {theme.percent_change > 0 ? `+${theme.percent_change}%` : `${theme.percent_change}%`}
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-4 text-xs text-slate-500">
                      <span>This week: <strong className="text-slate-800">{theme.count_this_week}</strong></span>
                      <span>•</span>
                      <span>Last week: {theme.count_last_week}</span>
                      <span>•</span>
                      <span className="inline-flex items-center gap-1 text-slate-600">
                        <Building2 className="h-3.5 w-3.5 text-slate-400" />
                        {theme.distinct_agencies_affected} {theme.distinct_agencies_affected === 1 ? 'agency' : 'agencies'} affected
                      </span>
                    </div>
                  </div>

                  {/* Actions & Product Bug Link */}
                  <div className="flex items-center gap-3">
                    {/* Product / Bug Link (OT16) */}
                    <div className="text-xs">
                      {isEditing ? (
                        <div className="flex items-center gap-1.5">
                          <input
                            type="url"
                            value={linkInput}
                            onChange={(e) => setLinkInput(e.target.value)}
                            placeholder="https://jira... or PROD-123"
                            className="w-48 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-500 focus:outline-none"
                          />
                          <button
                            onClick={() => handleSaveLink(theme.id)}
                            disabled={savingLink}
                            title="Save link"
                            className="rounded bg-blue-600 p-1 text-white hover:bg-blue-700"
                          >
                            <Check className="h-3.5 w-3.5" />
                          </button>
                          <button
                            onClick={() => setEditingThemeId(null)}
                            title="Cancel"
                            className="rounded bg-slate-200 p-1 text-slate-600 hover:bg-slate-300"
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ) : theme.product_or_bug_link ? (
                        <div className="flex items-center gap-1.5">
                          <a
                            href={theme.product_or_bug_link}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 rounded bg-blue-50 px-2 py-1 font-mono text-[11px] font-semibold text-blue-700 hover:bg-blue-100 hover:underline"
                          >
                            <ExternalLink className="h-3 w-3" />
                            {theme.product_or_bug_link.replace(/^https?:\/\//, '').slice(0, 24)}...
                          </a>
                          <button
                            onClick={() => handleStartEdit(theme)}
                            className="text-slate-400 hover:text-slate-600"
                            title="Edit link"
                          >
                            <Edit2 className="h-3 w-3" />
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => handleStartEdit(theme)}
                          className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-400 hover:text-blue-600"
                        >
                          + Link Bug / Backlog
                        </button>
                      )}
                    </div>

                    {/* Expand Samples Toggle */}
                    {theme.sample_tickets && theme.sample_tickets.length > 0 && (
                      <button
                        onClick={() => toggleExpand(theme.id)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-slate-900"
                      >
                        {theme.sample_tickets.length} sample {theme.sample_tickets.length === 1 ? 'ticket' : 'tickets'}
                        {isExpanded ? (
                          <ChevronDown className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronRight className="h-3.5 w-3.5" />
                        )}
                      </button>
                    )}
                  </div>
                </div>

                {/* Expanded Sample Tickets List */}
                {isExpanded && theme.sample_tickets && (
                  <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50/60 p-3 space-y-2">
                    <p className="text-[11px] font-semibold text-slate-600">Sample Tickets for &ldquo;{theme.name}&rdquo;:</p>
                    <div className="space-y-1.5">
                      {theme.sample_tickets.map((sample) => (
                        <div
                          key={sample.id}
                          className="flex items-center justify-between rounded bg-white p-2 border border-slate-200 text-xs"
                        >
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-bold text-blue-700">{sample.ref}</span>
                            <span className="font-mono text-slate-400 text-[11px]">{sample.tboh}</span>
                            <span className="font-medium text-slate-800 line-clamp-1">{sample.title}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                              {sample.priority}
                            </span>
                            {onSelectTicket && (
                              <button
                                onClick={() => onSelectTicket(sample.id)}
                                className="font-semibold text-blue-600 hover:underline"
                              >
                                View &rarr;
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
