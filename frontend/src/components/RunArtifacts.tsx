import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

interface RunArtifactsProps {
  runId: string;
}

interface Artifact {
  id: string;
  name: string;
  type: 'screenshot' | 'video' | 'trace' | 'har' | 'log';
  url: string;
  size: number;
  createdAt: string;
  stepIndex?: number;
}

export default function RunArtifacts({ runId }: RunArtifactsProps) {
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedArtifact, setSelectedArtifact] = useState<Artifact | null>(null);

  // Fetch artifacts
  useEffect(() => {
    const fetchArtifacts = async () => {
      try {
        setLoading(true);
        const response = await apiClient.get<Artifact[]>(`/api/v1/artifacts/runs/${runId}`);
        setArtifacts(response);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load artifacts');
      } finally {
        setLoading(false);
      }
    };

    if (runId) {
      fetchArtifacts();
      
      // Refresh artifacts every 5 seconds during active runs
      const interval = setInterval(fetchArtifacts, 5000);
      return () => clearInterval(interval);
    }
  }, [runId]);

  const getArtifactIcon = (type: string) => {
    switch (type) {
      case 'screenshot':
        return (
          <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
        );
      case 'video':
        return (
          <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
          </svg>
        );
      case 'trace':
        return (
          <svg className="w-5 h-5 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
          </svg>
        );
      case 'har':
        return (
          <svg className="w-5 h-5 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        );
      default:
        return (
          <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        );
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const downloadArtifact = async (artifact: Artifact) => {
    try {
      // Use raw fetch for blob download since apiClient.get() calls response.json()
      const response = await fetch(`http://localhost:8080/api/v1/artifacts/runs/${runId}/${artifact.id}/download`);
      
      if (!response.ok) {
        throw new Error(`Download failed: ${response.status}`);
      }
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', artifact.name);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Download failed:', err);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-32">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-600">{error}</p>
      </div>
    );
  }

  if (artifacts.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <svg className="w-12 h-12 mx-auto mb-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
        </svg>
        <p>No artifacts available yet</p>
        <p className="text-sm">Artifacts will appear as the test executes</p>
      </div>
    );
  }

  const screenshots = artifacts.filter(a => a.type === 'screenshot');
  const otherArtifacts = artifacts.filter(a => a.type !== 'screenshot');

  return (
    <div className="space-y-6">
      {/* Screenshots Gallery */}
      {screenshots.length > 0 && (
        <div>
          <h4 className="text-lg font-medium mb-3">Screenshots</h4>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {screenshots.map((artifact) => (
              <div
                key={artifact.id}
                className="relative group cursor-pointer bg-gray-100 rounded-lg overflow-hidden aspect-video"
                onClick={() => setSelectedArtifact(artifact)}
              >
                <img
                  src={artifact.url}
                  alt={artifact.name}
                  className="w-full h-full object-cover"
                />
                <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-all duration-200"></div>
                <div className="absolute bottom-2 left-2 right-2">
                  <div className="bg-black bg-opacity-75 text-white text-xs px-2 py-1 rounded">
                    Step {artifact.stepIndex !== undefined ? artifact.stepIndex + 1 : '?'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Other Artifacts */}
      {otherArtifacts.length > 0 && (
        <div>
          <h4 className="text-lg font-medium mb-3">Files</h4>
          <div className="space-y-2">
            {otherArtifacts.map((artifact) => (
              <div
                key={artifact.id}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <div className="flex items-center space-x-3">
                  {getArtifactIcon(artifact.type)}
                  <div>
                    <div className="font-medium">{artifact.name}</div>
                    <div className="text-sm text-gray-500">
                      {formatFileSize(artifact.size)} • {new Date(artifact.createdAt).toLocaleString()}
                    </div>
                  </div>
                </div>
                
                <button
                  onClick={() => downloadArtifact(artifact)}
                  className="flex items-center space-x-1 px-3 py-1 text-sm bg-blue-100 text-blue-700 rounded-md hover:bg-blue-200 transition-colors"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span>Download</span>
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Screenshot Modal */}
      {selectedArtifact && selectedArtifact.type === 'screenshot' && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4">
          <div className="relative max-w-4xl max-h-full">
            <button
              onClick={() => setSelectedArtifact(null)}
              className="absolute -top-10 right-0 text-white hover:text-gray-300"
            >
              <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <img
              src={selectedArtifact.url}
              alt={selectedArtifact.name}
              className="max-w-full max-h-full object-contain rounded-lg"
            />
            <div className="absolute bottom-0 left-0 right-0 bg-black bg-opacity-75 text-white p-4 rounded-b-lg">
              <div className="font-medium">{selectedArtifact.name}</div>
              <div className="text-sm opacity-75">
                Step {selectedArtifact.stepIndex !== undefined ? selectedArtifact.stepIndex + 1 : '?'} • 
                {new Date(selectedArtifact.createdAt).toLocaleString()}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}