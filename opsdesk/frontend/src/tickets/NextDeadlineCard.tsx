import React from 'react';
import { Calendar, Clock, Info } from 'lucide-react';

export interface NextDeadlineData {
  has_deadline: boolean;
  deadline_type: string | null;
  deadline_at: string | null;
  hours_until: number;
  display_text: string;
}

interface NextDeadlineCardProps {
  checkInAt: string | null;
  lcdAt: string | null;
  nextDeadline?: NextDeadlineData;
  urgencyScore?: number;
  urgencyBreakdown?: {
    priority_pts?: number;
    trip_clock_pts?: number;
    sla_share_pts?: number;
    agency_tier_pts?: number;
    hours_to_checkin?: number | null;
    hours_to_lcd?: number | null;
  };
}

export const NextDeadlineCard: React.FC<NextDeadlineCardProps> = ({
  checkInAt,
  lcdAt,
  nextDeadline,
  urgencyScore,
  urgencyBreakdown,
}) => {
  const formatDateTime = (isoString: string | null) => {
    if (!isoString) return 'Not set';
    try {
      const date = new Date(isoString);
      return date.toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return 'Invalid date';
    }
  };

  const getUrgencyColor = (score: number) => {
    if (score >= 75) return 'text-rose-700 bg-rose-50 border-rose-200';
    if (score >= 50) return 'text-orange-700 bg-orange-50 border-orange-200';
    if (score >= 25) return 'text-yellow-700 bg-yellow-50 border-yellow-200';
    return 'text-slate-600 bg-slate-50 border-slate-200';
  };

  const getDeadlineColor = (hoursUntil: number) => {
    if (hoursUntil <= 12) return 'text-rose-700 bg-rose-100';
    if (hoursUntil <= 24) return 'text-orange-700 bg-orange-100';
    if (hoursUntil <= 72) return 'text-yellow-700 bg-yellow-100';
    return 'text-blue-700 bg-blue-100';
  };

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
        <Calendar className="h-4 w-4 text-blue-600" />
        <h3 className="text-sm font-bold text-slate-900">Travel Deadlines</h3>
      </div>

      <div className="mt-3 space-y-3">
        {/* Next Deadline - Prominent Display */}
        {nextDeadline && nextDeadline.has_deadline && (
          <div
            className={`rounded-lg border p-3 ${getDeadlineColor(nextDeadline.hours_until)}`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 flex-shrink-0" />
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide opacity-75">
                    Next Deadline
                  </p>
                  <p className="text-sm font-bold">{nextDeadline.display_text}</p>
                </div>
              </div>

              {/* Tooltip Info */}
              <div className="group relative">
                <Info className="h-4 w-4 cursor-help opacity-60 hover:opacity-100" />
                <div className="invisible absolute right-0 top-6 z-50 w-64 rounded-lg border border-slate-300 bg-white p-3 text-xs text-slate-700 shadow-lg group-hover:visible">
                  <p className="font-semibold mb-1">Deadline Calculation</p>
                  <p>
                    The <strong>next deadline</strong> is the earliest of Check-in, LCD, or Departure dates.
                    This deadline affects:
                  </p>
                  <ul className="mt-2 space-y-1 list-disc list-inside">
                    <li>Urgency score (Trip-Clock points)</li>
                    <li>SLA window compression</li>
                    <li>Queue prioritization</li>
                  </ul>
                  {urgencyBreakdown && (
                    <div className="mt-2 pt-2 border-t border-slate-200">
                      <p className="font-semibold">Current Trip-Clock Points:</p>
                      <p className="text-blue-700 font-bold">
                        {urgencyBreakdown.trip_clock_pts || 0} / 35 pts
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {!nextDeadline?.has_deadline && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="text-sm text-slate-600 flex items-center gap-2">
              <Clock className="h-4 w-4" />
              No upcoming deadline
            </p>
          </div>
        )}

        {/* Individual Date Fields */}
        <div className="grid grid-cols-1 gap-2 text-sm">
          <div className="flex justify-between items-center py-2 border-b border-slate-100">
            <span className="text-slate-600 font-medium">Check-in:</span>
            <span className={`font-semibold ${checkInAt ? 'text-slate-900' : 'text-slate-400'}`}>
              {formatDateTime(checkInAt)}
            </span>
          </div>

          <div className="flex justify-between items-center py-2 border-b border-slate-100">
            <span className="text-slate-600 font-medium">
              LCD:
              <span className="ml-1 text-xs opacity-75">(Last Cancellation Date)</span>
            </span>
            <span className={`font-semibold ${lcdAt ? 'text-slate-900' : 'text-slate-400'}`}>
              {formatDateTime(lcdAt)}
            </span>
          </div>
        </div>

        {/* Urgency Score Display */}
        {typeof urgencyScore === 'number' && (
          <div className={`rounded-lg border p-3 ${getUrgencyColor(urgencyScore)}`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide opacity-75">
                  Urgency Score
                </p>
                <p className="text-2xl font-bold">{urgencyScore} / 100</p>
              </div>

              {urgencyBreakdown && (
                <div className="text-right text-xs space-y-0.5">
                  <div className="flex justify-between gap-4">
                    <span className="opacity-75">Priority:</span>
                    <span className="font-semibold">{urgencyBreakdown.priority_pts || 0} pts</span>
                  </div>
                  <div className="flex justify-between gap-4">
                    <span className="opacity-75">Trip-Clock:</span>
                    <span className="font-semibold">{urgencyBreakdown.trip_clock_pts || 0} pts</span>
                  </div>
                  <div className="flex justify-between gap-4">
                    <span className="opacity-75">SLA Share:</span>
                    <span className="font-semibold">{urgencyBreakdown.sla_share_pts || 0} pts</span>
                  </div>
                  <div className="flex justify-between gap-4">
                    <span className="opacity-75">Agency Tier:</span>
                    <span className="font-semibold">{urgencyBreakdown.agency_tier_pts || 0} pts</span>
                  </div>
                </div>
              )}
            </div>

            {/* Tooltip for urgency explanation */}
            <div className="mt-2 pt-2 border-t border-current border-opacity-20">
              <p className="text-xs opacity-75">
                Urgency drives queue ordering and routing decisions. Higher scores are routed first.
              </p>
            </div>
          </div>
        )}

        {/* SLA Multiplier Info */}
        {nextDeadline && nextDeadline.has_deadline && nextDeadline.hours_until < 168 && (
          <div className="rounded-lg bg-blue-50 border border-blue-200 p-3">
            <p className="text-xs font-semibold text-blue-900 mb-1">
              ⚡ SLA Window Compressed
            </p>
            <p className="text-xs text-blue-700">
              {nextDeadline.hours_until < 24 && 'SLA window reduced to 25% due to imminent deadline'}
              {nextDeadline.hours_until >= 24 && nextDeadline.hours_until < 72 && 'SLA window reduced to 50%'}
              {nextDeadline.hours_until >= 72 && nextDeadline.hours_until < 168 && 'SLA window reduced to 75%'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
