import React, { useState, useEffect } from 'react';
import {
  Save,
  RotateCcw,
  Clock,
  Sliders,
  History,
  CheckCircle2,
  AlertTriangle,
  Archive,
} from 'lucide-react';
import { LoadingSpinner } from '../foundation/LoadingSpinner';

interface ConfigViewProps {
  token: string;
}

export const ConfigView: React.FC<ConfigViewProps> = ({ token }) => {
  const [version, setVersion] = useState<number>(0);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Form states
  const [regionWeight, setRegionWeight] = useState(40);
  const [availWeight, setAvailWeight] = useState(25);
  const [capacityWeight, setCapacityWeight] = useState(20);
  const [skillWeight, setSkillWeight] = useState(15);

  const [slaUrgent, setSlaUrgent] = useState(4);
  const [slaHigh, setSlaHigh] = useState(8);
  const [slaNormal, setSlaNormal] = useState(24);
  const [slaLow, setSlaLow] = useState(48);

  const [retentionDays, setRetentionDays] = useState(90);

  const fetchConfig = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch('/api/v1/config', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to load config`);
      const data = await res.json();
      setVersion(data.version);

      const rw = data.config.routing_weights || {};
      setRegionWeight(rw.region ?? 40);
      setAvailWeight(rw.availability ?? 25);
      setCapacityWeight(rw.capacity ?? 20);
      setSkillWeight(rw.intent_skill ?? 15);

      const sh = data.config.sla_hours || {};
      setSlaUrgent(sh.urgent ?? 4);
      setSlaHigh(sh.high ?? 8);
      setSlaNormal(sh.normal ?? 24);
      setSlaLow(sh.low ?? 48);

      setRetentionDays(data.config.retention_days ?? 90);

      // Fetch history
      const histRes = await fetch('/api/v1/config/history', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (histRes.ok) {
        const histData = await histRes.json();
        setHistory(histData || []);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching configuration');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConfig();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSaving(true);
      setError(null);
      setSuccessMessage(null);

      const payload = {
        routing_weights: {
          region: Number(regionWeight),
          availability: Number(availWeight),
          capacity: Number(capacityWeight),
          intent_skill: Number(skillWeight),
        },
        sla_hours: {
          urgent: Number(slaUrgent),
          high: Number(slaHigh),
          normal: Number(slaNormal),
          low: Number(slaLow),
        },
        retention_days: Number(retentionDays),
      };

      const res = await fetch('/api/v1/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errJson = await res.json();
        throw new Error(errJson.detail || `HTTP ${res.status}: Failed to update config`);
      }

      const updated = await res.json();
      setVersion(updated.version);
      setSuccessMessage(`Configuration updated successfully! New active revision: v${updated.version}`);
      fetchConfig();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error updating configuration');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="p-12 text-center bg-white rounded-xl border border-slate-200 shadow-sm">
        <LoadingSpinner />
        <p className="mt-3 text-xs text-slate-500">Loading system configuration...</p>
      </div>
    );
  }

  const totalRoutingWeights = Number(regionWeight) + Number(availWeight) + Number(capacityWeight) + Number(skillWeight);

  return (
    <div className="space-y-6" data-testid="system-config-view">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">System Configuration & Tuning</h2>
            <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
              ACTIVE VERSION: v{version}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Tune algorithmic routing weights, travel-aware SLA windows, and nightly data retention rules.
          </p>
        </div>

        <button
          onClick={fetchConfig}
          className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reload</span>
        </button>
      </div>

      {successMessage && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg flex items-center space-x-2 text-xs text-emerald-800">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span className="font-semibold">{successMessage}</span>
        </div>
      )}

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg flex items-center space-x-2 text-xs text-rose-800">
          <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Section 1: Routing Weights */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center space-x-2">
                <Sliders className="w-4 h-4 text-blue-600" />
                <h3 className="text-sm font-bold text-slate-800">Routing Scorer Weights (0-100)</h3>
              </div>
              <span className={`text-[11px] font-bold ${totalRoutingWeights === 100 ? 'text-emerald-600' : 'text-amber-600'}`}>
                Total: {totalRoutingWeights} pts
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                  <span>Region Affinity Weight</span>
                  <span>{regionWeight}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={regionWeight}
                  onChange={(e) => setRegionWeight(Number(e.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>

              <div>
                <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                  <span>Agent Online Availability Weight</span>
                  <span>{availWeight}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={availWeight}
                  onChange={(e) => setAvailWeight(Number(e.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>

              <div>
                <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                  <span>Workload Capacity Weight</span>
                  <span>{capacityWeight}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={capacityWeight}
                  onChange={(e) => setCapacityWeight(Number(e.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>

              <div>
                <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                  <span>Intent Skill Match Weight</span>
                  <span>{skillWeight}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={skillWeight}
                  onChange={(e) => setSkillWeight(Number(e.target.value))}
                  className="w-full accent-blue-600"
                />
              </div>
            </div>
          </div>

          {/* Section 2: SLA Base Hours & Retention */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2 border-b border-slate-100 pb-3">
              <Clock className="w-4 h-4 text-amber-600" />
              <h3 className="text-sm font-bold text-slate-800">SLA Base Windows & Archival</h3>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="block text-slate-600 font-semibold mb-1">Urgent (hours)</label>
                <input
                  type="number"
                  min="1"
                  max="168"
                  value={slaUrgent}
                  onChange={(e) => setSlaUrgent(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 p-2 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-600 font-semibold mb-1">High (hours)</label>
                <input
                  type="number"
                  min="1"
                  max="168"
                  value={slaHigh}
                  onChange={(e) => setSlaHigh(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 p-2 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-600 font-semibold mb-1">Normal (hours)</label>
                <input
                  type="number"
                  min="1"
                  max="168"
                  value={slaNormal}
                  onChange={(e) => setSlaNormal(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 p-2 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-600 font-semibold mb-1">Low (hours)</label>
                <input
                  type="number"
                  min="1"
                  max="168"
                  value={slaLow}
                  onChange={(e) => setSlaLow(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 p-2 font-mono"
                />
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100">
              <div className="flex items-center space-x-2 mb-1">
                <Archive className="w-4 h-4 text-slate-500" />
                <label className="text-xs font-semibold text-slate-700">Nightly Retention (Days)</label>
              </div>
              <input
                type="number"
                min="7"
                max="365"
                value={retentionDays}
                onChange={(e) => setRetentionDays(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 p-2 text-xs font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">
                Closed tickets older than this threshold move to compressed archival tables.
              </p>
            </div>
          </div>
        </div>

        {/* Submit */}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow transition disabled:opacity-50"
            data-testid="save-config-btn"
          >
            <Save className="w-4 h-4" />
            <span>{saving ? 'Publishing Changes...' : 'Save & Publish Revision'}</span>
          </button>
        </div>
      </form>

      {/* Revision History */}
      {history.length > 0 && (
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center space-x-2 border-b border-slate-100 pb-2">
            <History className="w-4 h-4 text-slate-500" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Configuration Revision History
            </h3>
          </div>

          <div className="divide-y divide-slate-100 text-xs">
            {history.map((rev) => (
              <div key={rev.id} className="py-2.5 flex items-center justify-between">
                <div className="space-y-0.5">
                  <div className="flex items-center space-x-2">
                    <span className="font-bold text-slate-800 font-mono">v{rev.version}</span>
                    {rev.active && (
                      <span className="px-1.5 py-0.2 rounded text-[10px] bg-emerald-100 text-emerald-800 font-bold">
                        ACTIVE
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-400">
                    Published by <span className="text-slate-600 font-medium">{rev.created_by}</span> on{' '}
                    {rev.created_at ? new Date(rev.created_at).toLocaleString() : '—'}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
