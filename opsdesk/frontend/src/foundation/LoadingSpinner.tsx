import React from 'react';
import { Loader2 } from 'lucide-react';

interface LoadingSpinnerProps {
  label?: string;
  size?: 'sm' | 'md' | 'lg';
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  label = 'Loading...',
  size = 'md',
}) => {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-5 h-5',
    lg: 'w-7 h-7',
  };

  return (
    <div
      role="status"
      className="flex flex-col items-center justify-center p-8 space-y-2"
      data-testid="loading-spinner"
    >
      <Loader2 className={`${sizeClasses[size]} animate-spin text-accent`} />
      {label && <p className="text-[13px] font-medium text-ink-secondary">{label}</p>}
      <span className="sr-only">Loading</span>
    </div>
  );
};
