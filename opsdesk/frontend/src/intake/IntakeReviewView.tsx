import React, { useState, useEffect, useCallback } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  RotateCcw,
  CheckCircle2,
  XCircle,
  DollarSign,
  TrendingDown,
  Layers,
  Search,
} from 'lucide-react';

interface IntakeItem {
  id: string;
  ref: string;
  title: string;
  description: string;
  tboh: string;
  agency_id: string;
  intake_score: number;
  intake_color: string;
  intake_status: string;
  intake_reasons: string[];
  created_at: string;
}

interface CostAnalysis {
  measured_cost_per_ticket_usd: number;
  commercial_tool_cost_per_agent_month_usd: number;
  total_tickets_processed: number;
  total_hosting_cost_usd: number;
  comparative_commercial_cost_usd: number;
  estimated_monthly_savings_usd: number;
  savings_percentage: number;
  methodology: string;
}

interface IntakeReviewViewProps {
  token: string;
  onSelectTicket?: (ticketId: string) => void;
}

export const IntakeReviewView: React.FC<IntakeReviewViewProps> = ({ token, onSelectTicket }) => {
  const [items, setItems] = useState<IntakeItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'all' | 'red' | 'yellow'>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [costData, setCostData] = useState<CostAnalysis | null>(null);
  const [showCostModal, setShowCostModal] = useState<boolean>(false);

  // Override dialog state
  const [overrideItem, setOverrideItem] = useState<IntakeItem | null>(null);
  const [overrideScore, setOverrideScore] = useState<number>(20);
  const [overrideReason, setOverrideReason] = useState<string>('');
  const [overrideSubmitting, setOverrideSubmitting] = useState<boolean>(false);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const fetchItems = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const url = activeTab === 'all'
        ? '/api/v1/intake/items'
        : `/api/v1/intake/items?color=${activeTab}`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        throw new Error(`Failed to load intake items: ${res.statusText}`);
      }
      const data = await res.json();
      setItems(Array.isArray(data) ? data : data?.items || []);
    } catch (err: any) {
      setError(err.message || 'Error fetching intake items');
    } finally {
      setLoading(false);
    }
  }, [token, activeTab]);

  const fetchCostData = useCallback(async () => {
    try {
      const res = await fetch('/api/v1/config/cost-analysis', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setCostData(data);
      }
    } catch {
      // Non-blocking
    }
  }, [token]);

  useEffect(() => {
    fetchItems();
    fetchCostData();
  }, [fetchItems, fetchCostData]);

  const handleRelease = async (ticketId: string) => {
    try {
      setError(null);
      const res = await fetch(`/api/v1/intake/items/${ticketId}/release`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Release failed');
      }
      setActionSuccess(`Ticket successfully released to operational triage queue.`);
      setTimeout(() => setActionSuccess(null), 4000);
      fetchItems();
    } catch (err: any) {
      setError(err.message || 'Failed to release ticket');
    }
  };

  const handleSpam = async (ticketId: string) => {
    if (!window.confirm('Are you sure you want to confirm this ticket as spam? It will remain held in audit trail.')) {
      return;
    }
    try {
      setError(null);
      const res = await fetch(`/api/v1/intake/items/${ticketId}/spam`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Mark spam failed');
      }
      setActionSuccess(`Ticket marked as confirmed spam.`);
      setTimeout(() => setActionSuccess(null), 4000);
      fetchItems();
    } catch (err: any) {
      setError(err.message || 'Failed to mark spam');
    }
  };

  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!overrideItem) return;
    if (!overrideReason.trim() || overrideReason.trim().length < 5) {
      setError('A valid operational justification note is required to override intake scoring.');
      return;
    }

    try {
      setOverrideSubmitting(true);
      setError(null);
      const res = await fetch(`/api/v1/intake/items/${overrideItem.id}/override`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          new_score: overrideScore,
          reason: overrideReason.trim(),
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Override failed');
      }
      setActionSuccess(`Intake score successfully overridden for ticket ${overrideItem.ref}.`);
      setOverrideItem(null);
      setOverrideReason('');
      setTimeout(() => setActionSuccess(null), 4000);
      fetchItems();
    } catch (err: any) {
      setError(err.message || 'Failed to submit override');
    } finally {
      setOverrideSubmitting(false);
    }
  };

  const safeItems: IntakeItem[] = Array.isArray(items) ? items : (items as any)?.items || [];

  const filteredItems = safeItems.filter((item) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      item.ref.toLowerCase().includes(q) ||
      item.title.toLowerCase().includes(q) ||
      item.tboh.toLowerCase().includes(q)
    );
  });

  const redCount = safeItems.filter((i) => i.intake_color === 'red').length;
  const yellowCount = safeItems.filter((i) => i.intake_color === 'yellow').length;

  return (
    <div className="flex-1 overflow-y-auto bg-slate-50 p-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between pb-6 border-b border-slate-200 gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <ShieldAlert className="w-6 h-6 text-indigo-600" />
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Smart Intake Gate & Review Desk</h1>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Deterministic scoring (OT22 / OT23) isolates bursts, flood attacks, and phish while preserving legitimate agency repeats.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            type="button"
            onClick={() => setShowCostModal(true)}
            className="inline-flex items-center px-3.5 py-2 text-xs font-semibold rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100 transition shadow-sm"
          >
            <DollarSign className="w-4 h-4 mr-1 text-emerald-600" />
            Cost & Efficiency Analysis ($0.0034/ticket)
          </button>
          <button
            type="button"
            onClick={fetchItems}
            className="inline-flex items-center px-3 py-2 text-xs font-semibold rounded-lg bg-white text-slate-700 border border-slate-300 hover:bg-slate-50 transition shadow-sm"
          >
            <RotateCcw className="w-4 h-4 mr-1.5 text-slate-500" />
            Refresh
          </button>
        </div>
      </div>

      {/* Notifications */}
      {actionSuccess && (
        <div className="mt-4 p-3 bg-emerald-50 border border-emerald-200 rounded-lg text-emerald-800 text-sm flex items-center">
          <CheckCircle2 className="w-4 h-4 mr-2 text-emerald-600 flex-shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}
      {error && (
        <div className="mt-4 p-3 bg-rose-50 border border-rose-200 rounded-lg text-rose-800 text-sm flex items-center">
          <XCircle className="w-4 h-4 mr-2 text-rose-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
        <div className="bg-white p-4 rounded-xl border border-rose-200 shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-rose-700 uppercase tracking-wider">Held in Review (Red 70+)</span>
            <div className="text-2xl font-bold text-slate-900 mt-1">{redCount}</div>
            <p className="text-xs text-slate-500 mt-0.5">Isolated from triage until cleared</p>
          </div>
          <div className="w-10 h-10 rounded-lg bg-rose-50 text-rose-600 flex items-center justify-center">
            <AlertTriangle className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-amber-200 shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-amber-700 uppercase tracking-wider">Reviewable (Yellow 31-69)</span>
            <div className="text-2xl font-bold text-slate-900 mt-1">{yellowCount}</div>
            <p className="text-xs text-slate-500 mt-0.5">Flagged repeat/agency inquiries</p>
          </div>
          <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
            <Layers className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-indigo-700 uppercase tracking-wider">Hard Invariant OT22</span>
            <div className="text-xs font-bold text-slate-900 mt-1">Repetition &le; 40 Pts</div>
            <p className="text-xs text-slate-500 mt-0.5">Duplicates are always Yellow, never Red alone</p>
          </div>
          <div className="w-10 h-10 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Tabs and Search */}
      <div className="mt-6 flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="flex space-x-1 bg-slate-200/70 p-1 rounded-lg w-full sm:w-auto">
          <button
            type="button"
            onClick={() => setActiveTab('all')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
              activeTab === 'all' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            All Flagged ({items.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('red')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
              activeTab === 'red' ? 'bg-rose-600 text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Red Held ({redCount})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('yellow')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
              activeTab === 'yellow' ? 'bg-amber-600 text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Yellow Flagged ({yellowCount})
          </button>
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            placeholder="Search ref, title, TBOH..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-xs bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      {/* Table */}
      <div className="mt-4 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-slate-500 text-sm">Evaluating and loading intake tickets...</div>
        ) : filteredItems.length === 0 ? (
          <div className="p-8 text-center text-slate-500 text-sm">
            No tickets currently held or flagged in intake review.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider font-semibold">
                  <th className="py-3 px-4">Ticket Ref</th>
                  <th className="py-3 px-4">TBOH</th>
                  <th className="py-3 px-4">Title & Context</th>
                  <th className="py-3 px-4">Intake Score</th>
                  <th className="py-3 px-4">Deterministic Reasons</th>
                  <th className="py-3 px-4">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredItems.map((item) => {
                  const isRed = item.intake_color === 'red';
                  const isHeld = item.intake_status === 'held';
                  return (
                    <tr key={item.id} className="hover:bg-slate-50/80 transition">
                      <td className="py-3 px-4 font-mono font-medium text-slate-900">
                        <button
                          type="button"
                          onClick={() => onSelectTicket?.(item.id)}
                          className="text-blue-600 hover:underline"
                        >
                          {item.ref}
                        </button>
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-600">{item.tboh}</td>
                      <td className="py-3 px-4 max-w-xs">
                        <div className="font-medium text-slate-900 truncate">{item.title}</div>
                        <div className="text-slate-500 text-[11px] truncate">{item.description}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold ${
                            isRed
                              ? 'bg-rose-100 text-rose-800 border border-rose-300'
                              : 'bg-amber-100 text-amber-800 border border-amber-300'
                          }`}
                        >
                          {item.intake_score}/100 {item.intake_color.toUpperCase()}
                        </span>
                        <div className="text-[10px] text-slate-400 mt-0.5 capitalize">
                          Status: {item.intake_status}
                        </div>
                      </td>
                      <td className="py-3 px-4 max-w-sm">
                        <div className="flex flex-wrap gap-1">
                          {(item.intake_reasons || []).map((reason: string, idx: number) => (
                            <span
                              key={idx}
                              className="inline-block px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-mono border border-slate-200"
                            >
                              {reason}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex items-center space-x-2">
                          {isHeld && (
                            <button
                              type="button"
                              onClick={() => handleRelease(item.id)}
                              className="px-2.5 py-1 text-[11px] font-semibold rounded bg-emerald-600 text-white hover:bg-emerald-700 transition"
                              title="Release ticket to normal operational triage"
                            >
                              Release
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => {
                              setOverrideItem(item);
                              setOverrideScore(item.intake_score >= 70 ? 25 : 15);
                              setOverrideReason('');
                            }}
                            className="px-2.5 py-1 text-[11px] font-medium rounded border border-slate-300 text-slate-700 hover:bg-slate-100 transition"
                            title="Override score with mandatory operational reason"
                          >
                            Override
                          </button>
                          {isHeld && (
                            <button
                              type="button"
                              onClick={() => handleSpam(item.id)}
                              className="px-2 py-1 text-[11px] font-medium rounded text-rose-600 hover:bg-rose-50 transition"
                              title="Confirm as spam (preserved in audit)"
                            >
                              Spam
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Override Dialog Modal */}
      {overrideItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 w-full max-w-md p-6">
            <h3 className="text-lg font-bold text-slate-900">
              Override Intake Gate Score
            </h3>
            <p className="text-xs text-slate-500 mt-1">
              Ticket: <span className="font-mono font-medium">{overrideItem.ref}</span> (Current: {overrideItem.intake_score}/100)
            </p>

            <form onSubmit={handleOverrideSubmit} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  New Intake Score (0 to 100)
                </label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={overrideScore}
                  onChange={(e) => setOverrideScore(parseInt(e.target.value, 10) || 0)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                />
                <span className="text-[11px] text-slate-500 mt-1 block">
                  Scores &lt;30 release ticket to standard queues.
                </span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Mandatory Operational Justification
                </label>
                <textarea
                  rows={3}
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="e.g. Verified legitimate supplier burst after schedule cancellation..."
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setOverrideItem(null)}
                  className="px-3 py-1.5 text-xs font-medium text-slate-600 hover:text-slate-800"
                  disabled={overrideSubmitting}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={overrideSubmitting}
                  className="px-4 py-1.5 text-xs font-semibold bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
                >
                  {overrideSubmitting ? 'Saving...' : 'Confirm Override'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Cost & Efficiency Modal */}
      {showCostModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 w-full max-w-lg p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div className="flex items-center space-x-2">
                <TrendingDown className="w-5 h-5 text-emerald-600" />
                <h3 className="text-lg font-bold text-slate-900">Hosting Cost vs Commercial Pricing</h3>
              </div>
              <button
                type="button"
                onClick={() => setShowCostModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                &times;
              </button>
            </div>

            {costData ? (
              <div className="mt-4 space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg">
                    <div className="text-xs text-emerald-700 font-semibold uppercase">Measured OpsDesk Cost</div>
                    <div className="text-xl font-bold text-slate-900 mt-1">
                      ${costData.measured_cost_per_ticket_usd.toFixed(4)}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">per resolved ticket</div>
                  </div>
                  <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg">
                    <div className="text-xs text-slate-600 font-semibold uppercase">Commercial Add-On Cost</div>
                    <div className="text-xl font-bold text-slate-900 mt-1">
                      ${costData.commercial_tool_cost_per_agent_month_usd}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">per agent / month (Zendesk AI)</div>
                  </div>
                </div>

                <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-xs text-slate-700 space-y-1">
                  <div className="flex justify-between">
                    <span>Tickets Processed:</span>
                    <span className="font-semibold">{costData.total_tickets_processed}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>OpsDesk Total Hosting Cost:</span>
                    <span className="font-semibold">${costData.total_hosting_cost_usd.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Estimated Monthly Savings:</span>
                    <span className="font-semibold text-emerald-600">
                      ${costData.estimated_monthly_savings_usd.toFixed(2)} ({costData.savings_percentage}% savings)
                    </span>
                  </div>
                </div>

                <div className="text-[11px] text-slate-500 leading-relaxed">
                  <strong>Methodology:</strong> {costData.methodology}
                </div>
              </div>
            ) : (
              <div className="py-6 text-center text-xs text-slate-500">Loading cost telemetry...</div>
            )}

            <div className="mt-6 flex justify-end">
              <button
                type="button"
                onClick={() => setShowCostModal(false)}
                className="px-4 py-1.5 text-xs font-semibold bg-slate-800 text-white rounded-lg hover:bg-slate-900"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
