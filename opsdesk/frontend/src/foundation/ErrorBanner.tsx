import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

interface ErrorBannerProps {
  title?: string;
  message: string;
  correlationId?: string;
  onRetry?: () => void;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({
  title = 'An error occurred',
  message,
  correlationId,
  onRetry,
}) => {
  return (
    <div
      role="alert"
      className="p-4 rounded-panel bg-semantic-danger-bg border border-app-border text-semantic-danger-text"
      data-testid="error-banner"
    >
      <div className="flex items-start">
        <AlertCircle className="w-5 h-5 text-semantic-danger-text mt-0.5 flex-shrink-0" />
        <div className="ml-3 flex-1">
          <h4 className="text-sm font-semibold">{title}</h4>
          <p className="mt-1 text-[13px] text-ink-primary">{message}</p>
          {correlationId && (
            <p className="mt-2 text-xs font-mono text-ink-secondary">
              Reference ID: {correlationId}
            </p>
          )}
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="ml-4 ops-btn-secondary"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Retry
          </button>
        )}
      </div>
    </div>
  );
};
