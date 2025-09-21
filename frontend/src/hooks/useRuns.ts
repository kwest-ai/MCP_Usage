import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useState, useEffect, useCallback, useRef } from 'react';
import { apiClient } from '@/lib/api';
import { createRunSSE, SSEConnection } from '@/lib/sse';
import { Run, CreateRunRequest, RunStatus, AuditEvent, PaginatedResponse } from '@/types';

// Type for step updates in SSE stream
interface StepUpdate {
  stepIndex: number;
  status: string;
  data?: any;
  timestamp: Date;
}

// Stable default filters object
const EMPTY_FILTERS = {};

// Query keys - using stable references
export const runKeys = {
  all: ['runs'] as const,
  lists: () => [...runKeys.all, 'list'] as const,
  list: (filters: Record<string, any> = EMPTY_FILTERS) => [...runKeys.lists(), filters] as const,
  details: () => [...runKeys.all, 'detail'] as const,
  detail: (id: string) => [...runKeys.details(), id] as const,
  events: (id: string) => [...runKeys.detail(id), 'events'] as const,
};

// Fetch all runs
export const useRuns = (filters: Record<string, any> = EMPTY_FILTERS) => {
  return useQuery({
    queryKey: runKeys.list(filters),
    queryFn: () => apiClient.get<PaginatedResponse<Run>>('/api/v1/runs/', { params: filters }),
    staleTime: 30 * 1000, // 30 seconds - runs change frequently
    refetchInterval: 30 * 1000, // Auto-refresh every 30 seconds
  });
};

// Fetch single run
export const useRun = (id: string) => {
  return useQuery({
    queryKey: runKeys.detail(id),
    queryFn: () => apiClient.get<Run>(`/api/v1/runs/${id}`),
    enabled: !!id,
    staleTime: 10 * 1000, // 10 seconds
    refetchInterval: (query) => {
      // Stop refetching if run is completed
      const data = query.state.data as Run;
      return data?.status === 'running' ? 5 * 1000 : false;
    },
  });
};

// Create run mutation
export const useCreateRun = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateRunRequest) => 
      apiClient.post<Run>('/api/v1/runs/', data),
    onSuccess: (newRun) => {
      // Invalidate runs list
      queryClient.invalidateQueries({ queryKey: runKeys.lists() });
      
      // Set the new run data in cache
      queryClient.setQueryData(runKeys.detail(newRun.id), newRun);
    },
  });
};

// Cancel run mutation
export const useCancelRun = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => 
      apiClient.post(`/api/v1/runs/${id}/cancel`),
    onSuccess: (_, runId) => {
      // Invalidate run data to reflect cancellation
      queryClient.invalidateQueries({ queryKey: runKeys.detail(runId) });
      queryClient.invalidateQueries({ queryKey: runKeys.lists() });
    },
  });
};

// Real-time run monitoring with SSE
export const useRunStream = (runId: string | null) => {
  const [connectionStatus, setConnectionStatus] = useState<'connecting' | 'connected' | 'disconnected' | 'error'>('disconnected');
  const [steps, setSteps] = useState<StepUpdate[]>([]);
  const [runStatus, setRunStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const retryTimeoutRef = useRef<NodeJS.Timeout>();

  const cleanup = useRef(() => {});

  const connect = useCallback(() => {
    if (!runId) return;

    console.log(`Connecting to run stream for ${runId} (attempt ${retryCount + 1})`);
    setConnectionStatus('connecting');
    setError(null);

    const sse = createRunSSE(runId, {
      onStepUpdate: (stepIndex, status, data) => {
        console.log(`Step ${stepIndex} update:`, status, data);
        setSteps(prev => {
          const existing = prev.find(s => s.stepIndex === stepIndex);
          if (existing) {
            return prev.map(s => 
              s.stepIndex === stepIndex 
                ? { ...s, status, data, timestamp: new Date() }
                : s
            );
          }
          return [...prev, { stepIndex, status, data, timestamp: new Date() }];
        });
      },
      
      onRunComplete: (status, data) => {
        console.log('Run completed:', status, data);
        setRunStatus(status);
        setConnectionStatus('disconnected');
        setRetryCount(0); // Reset retry count on successful completion
      },
      
      onError: (error) => {
        console.error('SSE Error:', error);
        setError('Failed to connect to live updates: Connection lost');
        setConnectionStatus('error');
        
        // Exponential backoff retry (max 5 attempts)
        if (retryCount < 5) {
          const delay = Math.min(1000 * Math.pow(2, retryCount), 30000); // Cap at 30 seconds
          console.log(`Retrying connection in ${delay}ms (attempt ${retryCount + 1}/5)`);
          
          retryTimeoutRef.current = setTimeout(() => {
            setRetryCount(prev => prev + 1);
          }, delay);
        } else {
          setError('Failed to connect to live updates: Maximum retry attempts reached');
        }
      }
    });

    // Set connection status when successfully connected
    if (sse) {
      setConnectionStatus('connected');
      setRetryCount(0); // Reset retry count on successful connection
    }

    cleanup.current = () => {
      sse?.close();
      if (retryTimeoutRef.current) {
        clearTimeout(retryTimeoutRef.current);
      }
    };
  }, [runId, retryCount]);

  // Connect when runId changes or retry count changes
  useEffect(() => {
    connect();
    return cleanup.current;
  }, [connect]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cleanup.current();
    };
  }, []);

  return {
    steps,
    runStatus,
    connectionStatus,
    error,
    retry: () => {
      setRetryCount(0);
      setError(null);
    }
  };
};

// Get run artifacts
export const useRunArtifacts = (runId: string) => {
  return useQuery({
    queryKey: ['runs', runId, 'artifacts'],
    queryFn: () => apiClient.get(`/api/v1/runs/${runId}/artifacts`),
    enabled: !!runId,
    staleTime: 60 * 1000, // 1 minute
  });
};

// Get VNC session for run
export const useVNCSession = (runId: string) => {
  return useQuery({
    queryKey: ['runs', runId, 'vnc-session'],
    queryFn: () => apiClient.get(`/api/v1/runs/${runId}/vnc/session`),
    enabled: !!runId,
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 3,
  });
};

// Get run audit events (for console view)
export const useRunEvents = (runId: string) => {
  const queryClient = useQueryClient();
  
  return useQuery({
    queryKey: runKeys.events(runId),
    queryFn: () => apiClient.get<AuditEvent[]>(`/api/v1/runs/${runId}/events`),
    enabled: !!runId,
    staleTime: 10 * 1000,
    refetchInterval: (query) => {
      // Get the run from cache to check if it's still running
      const run = queryClient.getQueryData<Run>(runKeys.detail(runId));
      return run?.status === 'running' ? 5 * 1000 : false;
    },
  });
};

// Utility hook for run operations
export const useRunOperations = (runId: string) => {
  const createRun = useCreateRun();
  const cancelRun = useCancelRun();
  const runQuery = useRun(runId);

  const startRun = (testId: string, metadata?: Record<string, any>) => {
    return createRun.mutateAsync({ test_id: testId, metadata });
  };

  const cancelRunById = () => {
    return cancelRun.mutateAsync(runId);
  };

  const canCancel = runQuery.data?.status === 'running' || runQuery.data?.status === 'queued';

  return {
    startRun,
    cancelRun: cancelRunById,
    canCancel,
    isLoading: createRun.isPending || cancelRun.isPending,
    error: createRun.error || cancelRun.error,
  };
};

// Get run statistics
export const useRunStats = (timeRange?: string) => {
  return useQuery({
    queryKey: ['runs', 'stats', timeRange],
    queryFn: () => apiClient.get('/api/v1/runs/stats', { params: { timeRange } }),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};