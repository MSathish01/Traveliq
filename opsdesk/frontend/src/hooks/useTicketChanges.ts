import { useState, useCallback, useRef } from 'react';
import { usePolling } from './usePolling';

interface ChangesResponse {
  count: number;
  ticket_ids: string[];
  timestamp: string;
  updated_since: string;
}

interface TicketChangesState {
  /** Number of new or updated tickets */
  changeCount: number;
  
  /** IDs of changed tickets */
  changedTicketIds: string[];
  
  /** Whether actively checking for changes */
  isChecking: boolean;
  
  /** Last check timestamp */
  lastChecked: Date | null;
  
  /** Error from last check */
  error: Error | null;
  
  /** Acknowledge changes (clears the count) */
  acknowledgeChanges: () => void;
  
  /** Manually check for changes */
  checkNow: () => Promise<void>;
}

/**
 * T8: Hook for detecting ticket changes in real-time.
 * 
 * Uses polling to check for new or updated tickets since last check.
 * Shows "N new or updated" banner until user refreshes.
 * 
 * @param token - Auth token
 * @param interval - Polling interval in ms (default 8000)
 */
export function useTicketChanges(
  token: string,
  interval: number = 8000
): TicketChangesState {
  const [changeCount, setChangeCount] = useState(0);
  const [changedTicketIds, setChangedTicketIds] = useState<string[]>([]);
  const lastCheckRef = useRef<string | null>(new Date().toISOString());

  // Polling function
  const checkChanges = useCallback(async (): Promise<ChangesResponse> => {
    const params = new URLSearchParams();
    
    // Use last check timestamp if available
    if (lastCheckRef.current) {
      params.append('updated_since', lastCheckRef.current);
    }

    const url = `/api/v1/tickets/changes${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await fetch(url, {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: Failed to check for changes`);
    }

    const data: ChangesResponse = await response.json();
    
    // Update last check timestamp for next poll
    lastCheckRef.current = data.timestamp;
    
    // Accumulate changes (don't replace)
    if (data.count > 0) {
      setChangeCount(prev => prev + data.count);
      setChangedTicketIds(prev => {
        const newIds = data.ticket_ids.filter(id => !prev.includes(id));
        return [...prev, ...newIds];
      });
    }
    
    return data;
  }, [token]);

  // Use polling hook
  const { isPolling, error, lastPolled, poll } = usePolling(
    checkChanges,
    {
      interval,
      enabled: true,
      pauseWhenHidden: true,
      immediate: false,
    }
  );

  // Acknowledge changes (user clicked refresh)
  const acknowledgeChanges = useCallback(() => {
    setChangeCount(0);
    setChangedTicketIds([]);
  }, []);

  return {
    changeCount,
    changedTicketIds,
    isChecking: isPolling,
    lastChecked: lastPolled,
    error,
    acknowledgeChanges,
    checkNow: poll,
  };
}
