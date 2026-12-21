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
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-semantic-danger-text tabular-nums"
        data-testid="sla-badge-breached"
      >
        <AlertOctagon className="w-3.5 h-3.5 shrink-0" />
        <span>SLA BREACHED</span>
      </span>
    );
  }

  if (state === 'at_risk') {
    return (
      <span
        className="inline-flex items-center gap-1.5 text-xs font-medium text-semantic-warning-text tabular-nums"
        data-testid="sla-badge-at-risk"
      >
        <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
        <span>AT RISK (75%+)</span>
        {showDetails && timeRemainingMinutes !== undefined && timeRemainingMinutes !== null && (
          <span className="font-normal text-ink-secondary">({formatRemaining(timeRemainingMinutes)})</span>
        )}
      </span>
    );
  }

  return (
    <span
      className="inline-flex items-center gap-1.5 text-xs font-medium text-semantic-success-text tabular-nums"
      data-testid="sla-badge-on-track"
    >
      <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
      <span>SLA On Track</span>
      {showDetails && timeRemainingMinutes !== undefined && timeRemainingMinutes !== null && (
        <span className="font-normal text-ink-secondary">({formatRemaining(timeRemainingMinutes)})</span>
      )}
    </span>
  );
};
