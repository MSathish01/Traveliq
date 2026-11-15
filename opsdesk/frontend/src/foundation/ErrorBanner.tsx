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
      className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-900"
      data-testid="error-banner"
    >
      <div className="flex items-start">
        <AlertCircle className="w-5 h-5 text-rose-600 mt-0.5 flex-shrink-0" />
        <div className="ml-3 flex-1">
          <h4 className="text-sm font-semibold">{title}</h4>
          <p className="mt-1 text-sm text-rose-800">{message}</p>
          {correlationId && (
            <p className="mt-2 text-xs font-mono text-rose-600">
              Reference ID: {correlationId}
            </p>
          )}
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="ml-4 inline-flex items-center px-3 py-1.5 border border-rose-300 text-xs font-medium rounded-md text-rose-800 bg-white hover:bg-rose-100 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5 mr-1" />
            Retry
          </button>
        )}
      </div>
    </div>
  );
};
