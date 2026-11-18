import React from 'react';
import {
  Sparkles,
  CircleDot,
  Clock,
  AlertTriangle,
  CheckCircle2,
  Archive,
  Flame,
  ShieldCheck,
  AlertCircle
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

  const getStyleAndIcon = () => {
    switch (normStatus) {
      case 'new':
        return {
          bg: 'bg-blue-50 text-blue-700 border-blue-200',
          label: 'New',
          icon: <Sparkles className="w-3.5 h-3.5 mr-1 text-blue-600" />
        };
      case 'open':
        return {
          bg: 'bg-teal-50 text-teal-700 border-teal-200',
          label: 'Open',
          icon: <CircleDot className="w-3.5 h-3.5 mr-1 text-teal-600" />
        };
      case 'pending':
        return {
          bg: 'bg-amber-50 text-amber-700 border-amber-200',
          label: 'Pending',
          icon: <Clock className="w-3.5 h-3.5 mr-1 text-amber-600" />
        };
      case 'escalated':
        return {
          bg: 'bg-red-50 text-red-700 border-red-200',
          label: 'Escalated',
          icon: <AlertTriangle className="w-3.5 h-3.5 mr-1 text-red-600" />
        };
      case 'resolved':
        return {
          bg: 'bg-emerald-50 text-emerald-700 border-emerald-200',
          label: 'Resolved',
          icon: <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-emerald-600" />
        };
      case 'closed':
        return {
          bg: 'bg-slate-100 text-slate-700 border-slate-200',
          label: 'Closed',
          icon: <Archive className="w-3.5 h-3.5 mr-1 text-slate-600" />
        };
      default:
        return {
          bg: 'bg-gray-100 text-gray-700 border-gray-200',
          label: status,
          icon: <CircleDot className="w-3.5 h-3.5 mr-1 text-gray-500" />
        };
    }
  };

  const { bg, label, icon } = getStyleAndIcon();
  const paddingClass = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs';

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full border ${bg} ${paddingClass}`}
      data-testid="status-badge"
    >
      {icon}
      <span>{label}</span>
    </span>
  );
};

export const SlaBadge: React.FC<{ slaState: SlaStatus | string }> = ({ slaState }) => {
  switch (slaState.toLowerCase()) {
    case 'on_track':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
          <ShieldCheck className="w-3.5 h-3.5 mr-1 text-emerald-600" />
          On Track
        </span>
      );
    case 'at_risk':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-300 animate-pulse">
          <AlertCircle className="w-3.5 h-3.5 mr-1 text-amber-600" />
          At Risk
        </span>
      );
    case 'breached':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-bold bg-rose-50 text-rose-800 border border-rose-300">
          <Flame className="w-3.5 h-3.5 mr-1 text-rose-600" />
          Breached
        </span>
      );
    default:
      return null;
  }
};
