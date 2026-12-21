import React from 'react';
import { Inbox } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  actionText?: string;
  onAction?: () => void;
  icon?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  actionText,
  onAction,
  icon,
}) => {
  return (
    <div
      className="flex flex-col items-center justify-center p-8 text-center bg-app-surface border border-dashed border-app-border-strong rounded-panel"
      data-testid="empty-state"
    >
      <div className="w-10 h-10 mb-3 flex items-center justify-center rounded-panel bg-app-subtle text-ink-muted">
        {icon || <Inbox className="w-5 h-5" />}
      </div>
      <h3 className="text-sm font-semibold text-ink-primary">{title}</h3>
      <p className="mt-1 text-[13px] text-ink-secondary max-w-sm">{description}</p>
      {actionText && onAction && (
        <button
          onClick={onAction}
          className="mt-4 ops-btn-primary"
        >
          {actionText}
        </button>
      )}
    </div>
  );
};
