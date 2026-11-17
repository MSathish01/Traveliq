import React, { useState, useEffect } from 'react';
import { FastForward, RotateCcw, Clock, Sparkles } from 'lucide-react';

interface SimulationClockWidgetProps {
  token: string;
  onClockAdvanced?: () => void;
}

export const SimulationClockWidget: React.FC<SimulationClockWidgetProps> = ({
  token,
  onClockAdvanced,
}) => {
  const [simTime, setSimTime] = useState<string>('');
  const [offsetMinutes, setOffsetMinutes] = useState<number>(0);
  const [loading, setLoading] = useState(false);

  const fetchClockState = async () => {
    try {
      const res = await fetch('/api/v1/sla/clock', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSimTime(data.current_simulated_time);
        setOffsetMinutes(data.offset_minutes);
      }
    } catch (err) {
      console.error('Error fetching simulation clock', err);
    }
  };

  useEffect(() => {
    fetchClockState();
  }, [token]);

  const handleAdvance = async (minutes: number) => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/sla/clock/advance', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ minutes }),
      });
      if (res.ok) {
        const data = await res.json();
        setSimTime(data.current_simulated_time);
        setOffsetMinutes(data.offset_minutes);
        onClockAdvanced?.();
      }
    } catch (err) {
      console.error('Error advancing clock', err);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/sla/clock/reset', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSimTime(data.current_simulated_time);
        setOffsetMinutes(0);
        onClockAdvanced?.();
      }
    } catch (err) {
      console.error('Error resetting clock', err);
    } finally {
      setLoading(false);
    }
  };

  const formatOffset = (mins: number) => {
    if (mins === 0) return 'Live UTC';
    const d = Math.floor(mins / 1440);
    const h = Math.floor((mins % 1440) / 60);
    const m = mins % 60;
    const parts = [];
    if (d > 0) parts.push(`${d}d`);
    if (h > 0) parts.push(`${h}h`);
    if (m > 0 || parts.length === 0) parts.push(`${m}m`);
    return `+${parts.join(' ')} offset`;
  };

  return (
    <div
      className="inline-flex items-center space-x-2 bg-slate-900 text-white rounded-lg px-3 py-1.5 shadow-md border border-slate-700 text-xs"
      data-testid="simulation-clock-widget"
    >
      <div className="flex items-center space-x-1.5 text-indigo-400">
        <Clock className="w-3.5 h-3.5" />
        <span className="font-semibold text-slate-200">Trip Clock:</span>
      </div>

      <span className="font-mono text-slate-100 font-bold" data-testid="simulated-time-display">
        {simTime
          ? new Date(simTime).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          : '...'}
      </span>

      <span
        className={`px-1.5 py-0.2 rounded text-[10px] font-semibold ${
          offsetMinutes > 0
            ? 'bg-amber-400/20 text-amber-300 border border-amber-400/30'
            : 'bg-emerald-400/20 text-emerald-300'
        }`}
      >
        {formatOffset(offsetMinutes)}
      </span>

      <div className="h-4 w-px bg-slate-700 mx-1" />

      {/* Quick Advance Controls */}
      <div className="flex items-center space-x-1">
        <button
          onClick={() => handleAdvance(60)}
          disabled={loading}
          className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-semibold transition disabled:opacity-50"
          title="Advance clock by 1 hour"
          data-testid="clock-advance-1h"
        >
          +1h
        </button>
        <button
          onClick={() => handleAdvance(240)}
          disabled={loading}
          className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-semibold transition disabled:opacity-50"
          title="Advance clock by 4 hours"
          data-testid="clock-advance-4h"
        >
          +4h
        </button>
        <button
          onClick={() => handleAdvance(1440)}
          disabled={loading}
          className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-semibold transition disabled:opacity-50"
          title="Advance clock by 24 hours"
          data-testid="clock-advance-24h"
        >
          +1d
        </button>
        {offsetMinutes > 0 && (
          <button
            onClick={handleReset}
            disabled={loading}
            className="p-1 rounded bg-slate-800 hover:bg-rose-900 text-slate-300 hover:text-white transition disabled:opacity-50"
            title="Reset clock to live UTC"
            data-testid="clock-reset"
          >
            <RotateCcw className="w-3 h-3" />
          </button>
        )}
      </div>
    </div>
  );
};
