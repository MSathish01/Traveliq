import React from 'react';
import { AlertTriangle, AlertOctagon, CheckCircle2 } from 'lucide-react';

interface SlaBadgeProps {
  state?: 'on_track' | 'at_risk' | 'breached' | string;
  timeRemainingMinutes?: number | null;
  percentConsumed?: number | null;
  showDetails?: boolean;
}

export const SlaBadge: React.FC<SlaBadgeProps> = ({
  state = 'on_track',
  timeRemainingMinutes,
  percentConsumed: _percentConsumed,
  showDetails = false,
}) => {
  const formatRemaining = (mins: number) => {
    if (mins <= 0) return 'Breached';
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    if (h > 0) return `${h}h ${m}m left`;
    return `${m}m left`;
  };

  if (state === 'breached') {
    return (
      <span
        className="inline-flex items-center space-x-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-800 border border-rose-300 shadow-sm"
        data-testid="sla-badge-breached"
      >
        <AlertOctagon className="w-3.5 h-3.5 text-rose-600 animate-pulse" />
        <span>SLA BREACHED</span>
      </span>
    );
  }

  if (state === 'at_risk') {
    return (
      <span
        className="inline-flex items-center space-x-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300 shadow-sm"
        data-testid="sla-badge-at-risk"
      >
        <AlertTriangle className="w-3.5 h-3.5 text-amber-600 animate-bounce" />
        <span>AT RISK (75%+)</span>
        {showDetails && timeRemainingMinutes !== undefined && timeRemainingMinutes !== null && (
          <span className="font-normal text-amber-700">({formatRemaining(timeRemainingMinutes)})</span>
        )}
      </span>
    );
  }

  return (
    <span
      className="inline-flex items-center space-x-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-800 border border-emerald-200"
      data-testid="sla-badge-on-track"
    >
      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
      <span>SLA On Track</span>
      {showDetails && timeRemainingMinutes !== undefined && timeRemainingMinutes !== null && (
        <span className="text-emerald-700">({formatRemaining(timeRemainingMinutes)})</span>
      )}
    </span>
  );
};
