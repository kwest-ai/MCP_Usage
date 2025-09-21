import React, { useRef, useEffect, useState, memo, useCallback } from 'react';
import { API_CONFIG } from '../lib/api';

interface VNCViewerProps {
  runId: string;
  className?: string;
}

const VNCViewer = memo(function VNCViewer({ runId, className = '' }: VNCViewerProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [status, setStatus] = useState<'loading' | 'connected' | 'error'>('loading');
  const [error, setError] = useState<string>('');
  const [mounted, setMounted] = useState(true);

  const handleIframeLoad = useCallback(() => {
    if (mounted) {
      setStatus('connected');
      console.log('VNC iframe loaded successfully');
    }
  }, [mounted]);

  const handleIframeError = useCallback(() => {
    if (mounted) {
      setStatus('error');
      setError('Failed to load VNC viewer');
      console.error('VNC iframe failed to load');
    }
  }, [mounted]);

  useEffect(() => {
    setMounted(true);
    
    // Simple timeout to show loading for a brief moment
    const timer = setTimeout(() => {
      if (mounted) {
        setStatus('loading');
      }
    }, 100);

    return () => {
      setMounted(false);
      clearTimeout(timer);
    };
  }, [runId]); // Only depend on runId

  if (status === 'error') {
    return (
      <div className={`flex items-center justify-center h-96 bg-gray-100 border-2 border-dashed border-gray-300 rounded-lg ${className}`}>
        <div className="text-center">
          <div className="text-red-600 text-lg font-medium mb-2">VNC Connection Error</div>
          <div className="text-gray-600 mb-4">{error}</div>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`relative ${className}`}>
      {status === 'loading' && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-100 z-10">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <div className="text-gray-600">Loading VNC viewer...</div>
          </div>
        </div>
      )}
      
      {/* Status indicator */}
      <div className="absolute top-4 left-4 z-20 bg-white bg-opacity-90 rounded-lg px-3 py-2 shadow-sm">
        <div className="flex items-center space-x-2">
          <div className={`w-3 h-3 rounded-full ${
            status === 'connected' ? 'bg-green-500' : 
            status === 'loading' ? 'bg-yellow-500' : 'bg-red-500'
          }`}></div>
          <span className="text-sm font-medium">
            {status === 'connected' ? 'VNC Connected' : 
             status === 'loading' ? 'Connecting...' : 'Connection Error'}
          </span>
        </div>
      </div>
      
      {/* noVNC iframe */}
      <iframe
        ref={iframeRef}
        src={`${API_CONFIG.VNC_URL}/vnc.html?autoconnect=true&reconnect=true&resize=scale&show_dot=true`}
        className="w-full h-full border-0"
        style={{ minHeight: '600px' }}
        title="VNC Browser Automation Viewer"
        sandbox="allow-same-origin allow-scripts allow-forms allow-popups"
        onLoad={handleIframeLoad}
        onError={handleIframeError}
      />
    </div>
  );
});

export default VNCViewer;