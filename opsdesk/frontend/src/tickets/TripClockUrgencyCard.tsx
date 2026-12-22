import React, { useState } from 'react';
import { AlertTriangle, ChevronDown, ChevronUp, Zap } from 'lucide-react';

interface UrgencyBreakdown {
  priority_pts?: number;
  trip_clock_pts?: number;
  sla_share_pts?: number;
  agency_tier_pts?: number;
  hours_to_checkin?: number | null;
  hours_to_lcd?: number | null;
}

interface TripClockUrgencyCardProps {
  urgencyScore?: number;
  urgencyBreakdown?: UrgencyBreakdown;
  saveWindowActive?: boolean;
  saveWindowBreachMinutes?: number | null;
  slaState?: string | null;
  onEscalateClick?: () => void;
}

export const TripClockUrgencyCard: React.FC<TripClockUrgencyCardProps> = ({
  urgencyScore = 0,
  urgencyBreakdown,
  saveWindowActive,
  saveWindowBreachMinutes,
  slaState,
  onEscalateClick,
}) => {
  const [expanded, setExpanded] = useState<boolean>(false);
  const showSaveWindowAlert =
    Boolean(saveWindowActive) &&
    slaState !== 'breached' &&
    (saveWindowBreachMinutes === null || saveWindowBreachMinutes === undefined || saveWindowBreachMinutes > 0);

  const getScoreColor = (score: number) => {
    if (score >= 75) return 'text-rose-700 bg-rose-50 border-rose-300';
    if (score >= 45) return 'text-amber-700 bg-amber-50 border-amber-300';
    return 'text-emerald-700 bg-emerald-50 border-emerald-300';
  };

  const getScoreBarColor = (score: number) => {
    if (score >= 75) return 'bg-rose-500';
    if (score >= 45) return 'bg-amber-500';
    return 'bg-emerald-500';
  };

  return (
    <div className="space-y-3">
      {/* Save Window Breach Alert (OT15) */}
      {showSaveWindowAlert && (
        <div className="p-3.5 rounded-xl bg-rose-50 border-2 border-rose-300 text-rose-900 shadow-sm animate-pulse-slow">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start space-x-2.5">
              <AlertTriangle className="w-5 h-5 text-rose-600 flex-shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-rose-700">
                  Save Window Active (OT15 Alert)
                </div>
                <div className="text-sm font-semibold mt-0.5">
                  Queue backlog handling time exceeds remaining SLA buffer!
                </div>
                <div className="text-xs text-rose-700 mt-1">
                  Expected SLA breach in{' '}
                  <span className="font-bold underline">
                    {saveWindowBreachMinutes !== null && saveWindowBreachMinutes !== undefined
                      ? `${saveWindowBreachMinutes} minutes`
                      : 'shortly'}
                  </span>
                  . Immediate intervention recommended.
                </div>
              </div>
            </div>
            {onEscalateClick && (
              <button
                type="button"
                onClick={onEscalateClick}
                className="px-3 py-1.5 text-xs font-bold bg-rose-600 text-white rounded-lg hover:bg-rose-700 shadow-sm transition flex-shrink-0"
              >
                1-Click Escalate
              </button>
            )}
          </div>
        </div>
      )}

      {/* Trip-Clock Urgency Score Card (Phase 8A) */}
      <div className="p-3.5 bg-white rounded-xl border border-slate-200 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Zap className="w-4 h-4 text-amber-500" />
            <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Trip-Clock Urgency (OT15)
            </span>
          </div>
          <div className="flex items-center space-x-2">
            <span
              className={`px-2 py-0.5 rounded text-xs font-extrabold border ${getScoreColor(
                urgencyScore
              )}`}
            >
              {urgencyScore} / 100
            </span>
            <button
              type="button"
              onClick={() => setExpanded(!expanded)}
              className="text-slate-400 hover:text-slate-600 p-0.5"
              aria-label="Toggle breakdown"
            >
              {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-2.5 w-full bg-slate-100 rounded-full h-1.5 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-300 ${getScoreBarColor(
              urgencyScore
            )}`}
            style={{ width: `${Math.min(100, Math.max(5, urgencyScore))}%` }}
          />
        </div>

        {/* Breakdown details */}
        {expanded && urgencyBreakdown && (
          <div className="mt-3 pt-3 border-t border-slate-100 text-xs space-y-2">
            <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
              Score Dimension Breakdown
            </div>

            <div className="flex justify-between items-center text-slate-700">
              <span className="text-slate-500">Priority Weight (max 35):</span>
              <span className="font-semibold">{urgencyBreakdown.priority_pts ?? 0} pts</span>
            </div>

            <div className="flex justify-between items-center text-slate-700">
              <span className="text-slate-500">
                Departure / LCD Proximity (max 35):
                {urgencyBreakdown.hours_to_checkin !== null && urgencyBreakdown.hours_to_checkin !== undefined && (
                  <span className="text-[10px] text-slate-400 ml-1">
                    ({urgencyBreakdown.hours_to_checkin.toFixed(1)}h to check-in)
                  </span>
                )}
              </span>
              <span className="font-semibold">{urgencyBreakdown.trip_clock_pts ?? 0} pts</span>
            </div>

            <div className="flex justify-between items-center text-slate-700">
              <span className="text-slate-500">SLA Elapsed Share (max 20):</span>
              <span className="font-semibold">{urgencyBreakdown.sla_share_pts ?? 0} pts</span>
            </div>

            <div className="flex justify-between items-center text-slate-700">
              <span className="text-slate-500">Agency Tier Weight (max 10):</span>
              <span className="font-semibold">{urgencyBreakdown.agency_tier_pts ?? 0} pts</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
