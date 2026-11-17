import React from 'react';
import { ShieldAlert, FileQuestion, ServerCrash, ArrowLeft } from 'lucide-react';

interface SystemViewProps {
  onBack: () => void;
  message?: string;
  correlationId?: string;
}

export const ForbiddenView: React.FC<SystemViewProps> = ({
  onBack,
  message = "You do not have the required permissions to access this screen or perform this operation.",
}) => {
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6" data-testid="forbidden-view">
      <div className="max-w-md w-full bg-white rounded-2xl border border-rose-200 p-8 shadow-sm text-center space-y-4">
        <div className="w-14 h-14 bg-rose-100 text-rose-600 rounded-full flex items-center justify-center mx-auto shadow-inner">
          <ShieldAlert className="w-7 h-7" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">403: Access Restricted</h2>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            {message}
          </p>
        </div>
        <div className="pt-2">
          <button
            onClick={onBack}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Return to Allowed Dashboard</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export const NotFoundView: React.FC<SystemViewProps> = ({
  onBack,
  message = "The requested ticket, queue, or resource could not be found.",
}) => {
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6" data-testid="not-found-view">
      <div className="max-w-md w-full bg-white rounded-2xl border border-slate-200 p-8 shadow-sm text-center space-y-4">
        <div className="w-14 h-14 bg-slate-100 text-slate-500 rounded-full flex items-center justify-center mx-auto">
          <FileQuestion className="w-7 h-7" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">404: Resource Not Found</h2>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            {message}
          </p>
        </div>
        <div className="pt-2">
          <button
            onClick={onBack}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700 transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Safety</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export const ServerErrorView: React.FC<SystemViewProps> = ({
  onBack,
  message = "An unexpected server error occurred while processing your request.",
  correlationId,
}) => {
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6" data-testid="server-error-view">
      <div className="max-w-md w-full bg-white rounded-2xl border border-amber-200 p-8 shadow-sm text-center space-y-4">
        <div className="w-14 h-14 bg-amber-100 text-amber-600 rounded-full flex items-center justify-center mx-auto shadow-inner">
          <ServerCrash className="w-7 h-7" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">500: Server Exception</h2>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            {message}
          </p>
          {correlationId && (
            <p className="mt-2 text-[10px] font-mono text-slate-400 bg-slate-50 p-1.5 rounded border border-slate-200">
              Correlation ID: {correlationId}
            </p>
          )}
        </div>
        <div className="pt-2">
          <button
            onClick={onBack}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Reload Application</span>
          </button>
        </div>
      </div>
    </div>
  );
};
