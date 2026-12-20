import { useEffect, useRef, useState, useCallback } from 'react';

export interface PollingOptions {
  /**
   * Polling interval in milliseconds
   * @default 8000 (8 seconds)
   */
  interval?: number;
  
  /**
   * Whether polling is enabled
   * @default true
   */
  enabled?: boolean;
  
  /**
   * Whether to pause polling when tab is hidden
   * @default true
   */
  pauseWhenHidden?: boolean;

  /**
   * Whether to run an initial poll immediately on mount
   * @default true
   */
  immediate?: boolean;
}

export interface PollingState<T> {
  /** Latest polled data */
  data: T | null;
  
  /** Whether currently polling */
  isPolling: boolean;
  
  /** Error from last poll */
  error: Error | null;
  
  /** Timestamp of last successful poll */
  lastPolled: Date | null;
  
  /** Manually trigger a poll */
  poll: () => Promise<void>;
  
  /** Pause polling */
  pause: () => void;
  
  /** Resume polling */
  resume: () => void;
}

/**
 * T8: Polling hook for near-real-time updates.
 * 
 * Features:
 * - Configurable interval (default 8s)
 * - Automatic pause when browser tab hidden
 * - Resume on tab focus
 * - Manual poll trigger
 * - Error handling
 * 
 * @example
 * const { data, poll } = usePolling(
 *   () => fetch('/api/changes').then(r => r.json()),
 *   { interval: 8000 }
 * );
 */
export function usePolling<T>(
  pollFn: () => Promise<T>,
  options: PollingOptions = {}
): PollingState<T> {
  const {
    interval = 8000,
    enabled = true,
    pauseWhenHidden = true,
    immediate = true,
  } = options;

  const [data, setData] = useState<T | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [lastPolled, setLastPolled] = useState<Date | null>(null);
  const [isPaused, setIsPaused] = useState(false);

  const intervalRef = useRef<number | null>(null);
  const isMountedRef = useRef(true);

  // Manual poll function
  const poll = useCallback(async () => {
    if (!isMountedRef.current) return;

    setIsPolling(true);
    setError(null);

    try {
      const result = await pollFn();
      
      if (isMountedRef.current) {
        setData(result);
        setLastPolled(new Date());
      }
    } catch (err) {
      if (isMountedRef.current) {
        setError(err instanceof Error ? err : new Error('Polling failed'));
      }
    } finally {
      if (isMountedRef.current) {
        setIsPolling(false);
      }
    }
  }, [pollFn]);

  // Pause polling
  const pause = useCallback(() => {
    setIsPaused(true);
    if (intervalRef.current !== null) {
      window.clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  // Resume polling
  const resume = useCallback(() => {
    setIsPaused(false);
  }, []);

  // Set up polling interval
  useEffect(() => {
    if (!enabled || isPaused) {
      if (intervalRef.current !== null) {
        window.clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      return;
    }

    // Initial poll
    if (immediate) {
      void poll();
    }

    // Set up interval
    intervalRef.current = window.setInterval(() => {
      void poll();
    }, interval);

    return () => {
      if (intervalRef.current !== null) {
        window.clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [enabled, isPaused, interval, immediate, poll]);

  // Handle visibility change (pause when tab hidden)
  useEffect(() => {
    if (!pauseWhenHidden) return;

    const handleVisibilityChange = () => {
      if (document.hidden) {
        pause();
      } else {
        resume();
        // Poll immediately when tab becomes visible again
        void poll();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);

    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [pauseWhenHidden, pause, resume, poll]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isMountedRef.current = false;
      if (intervalRef.current !== null) {
        window.clearInterval(intervalRef.current);
      }
    };
  }, []);

  return {
    data,
    isPolling,
    error,
    lastPolled,
    poll,
    pause,
    resume,
  };
}
