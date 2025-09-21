import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Artifact } from '@/types';

// Query keys - using stable references
export const artifactKeys = {
  all: ['artifacts'] as const,
  byRun: (runId: string) => [...artifactKeys.all, 'run', runId] as const,
  byType: (runId: string, type: string) => [...artifactKeys.byRun(runId), 'type', type] as const,
  detail: (id: string) => [...artifactKeys.all, 'detail', id] as const,
};

// Get artifacts for a specific run
export const useRunArtifacts = (runId: string, options: { type?: string } = {}) => {
  return useQuery({
    queryKey: options.type 
      ? artifactKeys.byType(runId, options.type)
      : artifactKeys.byRun(runId),
    queryFn: () => apiClient.get<Artifact[]>(`/runs/${runId}/artifacts`, {
      params: options.type ? { type: options.type } : undefined
    }),
    enabled: !!runId,
    staleTime: 60 * 1000, // 1 minute
  });
};

// Get screenshots for a run
export const useRunScreenshots = (runId: string) => {
  return useRunArtifacts(runId, { type: 'screenshot' });
};

// Get videos for a run
export const useRunVideos = (runId: string) => {
  return useRunArtifacts(runId, { type: 'video' });
};

// Get trace files for a run
export const useRunTraces = (runId: string) => {
  return useRunArtifacts(runId, { type: 'trace' });
};

// Get HAR files for a run
export const useRunHARFiles = (runId: string) => {
  return useRunArtifacts(runId, { type: 'har' });
};

// Get logs for a run
export const useRunLogs = (runId: string) => {
  return useRunArtifacts(runId, { type: 'log' });
};

// Get artifact download URL
export const getArtifactDownloadUrl = (artifactId: string): string => {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';
  const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
  
  const url = new URL(`/artifacts/${artifactId}/download`, baseUrl);
  if (token) {
    url.searchParams.set('token', token);
  }
  
  return url.toString();
};

// Get artifact preview URL (for images/videos)
export const getArtifactPreviewUrl = (artifactId: string): string => {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';
  const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
  
  const url = new URL(`/artifacts/${artifactId}/preview`, baseUrl);
  if (token) {
    url.searchParams.set('token', token);
  }
  
  return url.toString();
};

// Utility hook for artifact operations
export const useArtifactOperations = (runId: string) => {
  const artifacts = useRunArtifacts(runId);
  const screenshots = useRunScreenshots(runId);
  const videos = useRunVideos(runId);
  const traces = useRunTraces(runId);
  const harFiles = useRunHARFiles(runId);
  const logs = useRunLogs(runId);

  // Group artifacts by type
  const artifactsByType = {
    screenshots: screenshots.data || [],
    videos: videos.data || [],
    traces: traces.data || [],
    harFiles: harFiles.data || [],
    logs: logs.data || [],
  };

  // Download artifact
  const downloadArtifact = (artifactId: string, filename: string) => {
    const url = getArtifactDownloadUrl(artifactId);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Download all artifacts as ZIP
  const downloadAllArtifacts = () => {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';
    const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
    
    const url = new URL(`/runs/${runId}/artifacts/download`, baseUrl);
    if (token) {
      url.searchParams.set('token', token);
    }
    
    const link = document.createElement('a');
    link.href = url.toString();
    link.download = `run-${runId}-artifacts.zip`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return {
    artifacts: artifacts.data || [],
    artifactsByType,
    downloadArtifact,
    downloadAllArtifacts,
    isLoading: artifacts.isLoading,
    error: artifacts.error,
    refetch: artifacts.refetch,
  };
};

// Get artifact metadata
export const useArtifactMetadata = (artifactId: string) => {
  return useQuery({
    queryKey: artifactKeys.detail(artifactId),
    queryFn: () => apiClient.get<Artifact>(`/artifacts/${artifactId}`),
    enabled: !!artifactId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

// Utility functions for artifact handling
export const artifactUtils = {
  // Check if artifact is an image
  isImage: (artifact: Artifact): boolean => {
    return artifact.type === 'screenshot' || 
           artifact.filename.match(/\.(jpg|jpeg|png|gif|webp)$/i) !== null;
  },

  // Check if artifact is a video
  isVideo: (artifact: Artifact): boolean => {
    return artifact.type === 'video' || 
           artifact.filename.match(/\.(mp4|webm|avi|mov)$/i) !== null;
  },

  // Check if artifact can be previewed inline
  canPreview: (artifact: Artifact): boolean => {
    return artifactUtils.isImage(artifact) || artifactUtils.isVideo(artifact);
  },

  // Get artifact icon based on type
  getIcon: (artifact: Artifact): string => {
    switch (artifact.type) {
      case 'screenshot':
        return '📷';
      case 'video':
        return '🎥';
      case 'trace':
        return '🔍';
      case 'har':
        return '📊';
      case 'log':
        return '📄';
      default:
        return '📎';
    }
  },

  // Format artifact type for display
  formatType: (type: string): string => {
    switch (type) {
      case 'screenshot':
        return 'Screenshot';
      case 'video':
        return 'Video Recording';
      case 'trace':
        return 'Trace File';
      case 'har':
        return 'HAR File';
      case 'log':
        return 'Log File';
      default:
        return 'File';
    }
  },
};