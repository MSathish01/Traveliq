import React from 'react';
import {
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

export type TicketStatus = 'new' | 'open' | 'pending' | 'escalated' | 'resolved' | 'closed';
export type SlaStatus = 'on_track' | 'at_risk' | 'breached';
export type PriorityLevel = 'urgent' | 'high' | 'normal' | 'low';

interface StatusBadgeProps {
  status: TicketStatus | string;
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const normStatus = status.toLowerCase();

  const getStyleAndDot = () => {
    switch (normStatus) {
      case 'new':
        return {
          container: 'bg-semantic-info-bg text-semantic-info-text',
          dot: 'bg-semantic-info-text',
          label: 'New',
        };
      case 'open':
        return {
          container: 'bg-semantic-info-bg text-semantic-info-text',
          dot: 'bg-semantic-info-text',
          label: 'Open',
        };
      case 'pending':
        return {
          container: 'bg-semantic-warning-bg text-semantic-warning-text',
          dot: 'bg-semantic-warning-text',
          label: 'Pending',
        };
      case 'escalated':
        return {
          container: 'bg-semantic-danger-bg text-semantic-danger-text',
          dot: 'bg-semantic-danger-text',
          label: 'Escalated',
        };
      case 'resolved':
        return {
          container: 'bg-semantic-success-bg text-semantic-success-text',
          dot: 'bg-semantic-success-text',
          label: 'Resolved',
        };
      case 'closed':
        return {
          container: 'bg-semantic-neutral-bg text-semantic-neutral-text',
          dot: 'bg-semantic-neutral-text',
          label: 'Closed',
        };
      default:
        return {
          container: 'bg-semantic-neutral-bg text-semantic-neutral-text',
          dot: 'bg-semantic-neutral-text',
          label: status,
        };
    }
  };

  const { container, dot, label } = getStyleAndDot();
  const sizeClass = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-0.5 text-xs';

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-medium rounded-control ${container} ${sizeClass}`}
      data-testid="status-badge"
    >
      <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${dot}`} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
};

export const SlaBadge: React.FC<{ slaState: SlaStatus | string }> = ({ slaState }) => {
  switch (slaState.toLowerCase()) {
    case 'on_track':
      return (
        <span className="inline-flex items-center gap-1 text-xs font-medium text-semantic-success-text">
          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
          <span>On Track</span>
        </span>
      );
    case 'at_risk':
      return (
        <span className="inline-flex items-center gap-1 text-xs font-medium text-semantic-warning-text">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>At Risk</span>
        </span>
      );
    case 'breached':
      return (
        <span className="inline-flex items-center gap-1 text-xs font-semibold text-semantic-danger-text">
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>Breached</span>
        </span>
      );
    default:
      return null;
  }
};
