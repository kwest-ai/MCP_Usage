import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import SimpleRFBVNCViewer from '../../components/SimpleRFBVNCViewer';
import Link from 'next/link';

interface RunDetails {
  id: string;
  test_id: string;
  status: string;
  enable_vnc: boolean;
  created_at: string;
  browser_matrix: Array<{
    family: string;
    viewport: string;
    locale: string;
  }>;
}

interface VNCStatus {
  available: boolean;
  status: string;
  vnc_port?: number;
  websocket_port?: number;
  server_running?: boolean;
  connection_url?: string;
  session_id?: string;
  message?: string;
}

export default function RunVNCPage() {
  const router = useRouter();
  const { runId } = router.query;
  const [runDetails, setRunDetails] = useState<RunDetails | null>(null);
  const [vncStatus, setVNCStatus] = useState<VNCStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchRunDetails = async () => {
    if (!runId || typeof runId !== 'string') return;
    
    try {
      const response = await fetch(`http://localhost:8080/api/runs/${runId}`);
      
      if (!response.ok) {
        throw new Error(`Failed to fetch run details: ${response.statusText}`);
      }
      
      const data = await response.json();
      setRunDetails(data);
      
    } catch (err) {
      console.error('Error fetching run details:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch run details');
    }
  };

  const fetchVNCStatus = async () => {
    if (!runId || typeof runId !== 'string') return;
    
    try {
      const response = await fetch(`http://localhost:8080/api/vnc/runs/${runId}/vnc/status`);
      
      if (!response.ok) {
        throw new Error(`Failed to fetch VNC status: ${response.statusText}`);
      }
      
      const data = await response.json();
      setVNCStatus(data);
      
    } catch (err) {
      console.error('Error fetching VNC status:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch VNC status');
    }
  };

  const createVNCSession = async () => {
    if (!runId || typeof runId !== 'string') return;
    
    setRefreshing(true);
    try {
      const response = await fetch(`http://localhost:8080/api/vnc/runs/${runId}/vnc/create`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`Failed to create VNC session: ${response.statusText}`);
      }
      
      // Refresh VNC status after creating session
      await fetchVNCStatus();
      
    } catch (err) {
      console.error('Error creating VNC session:', err);
      setError(err instanceof Error ? err.message : 'Failed to create VNC session');
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      await Promise.all([fetchRunDetails(), fetchVNCStatus()]);
      setLoading(false);
    };

    loadData();
  }, [runId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-gray-600">Loading run details...</div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-lg mb-4">Error</div>
          <div className="text-gray-600 mb-4">{error}</div>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <nav className="flex items-center space-x-2 text-sm text-gray-500 mb-2">
                <Link href="/runs" className="hover:text-blue-600">
                  Test Runs
                </Link>
                <span>→</span>
                <Link href={`/runs/${runId}`} className="hover:text-blue-600">
                  Run {runId}
                </Link>
                <span>→</span>
                <span className="text-gray-900">VNC Viewer</span>
              </nav>
              <h1 className="text-2xl font-bold text-gray-900">
                Live Browser Automation
              </h1>
              <p className="text-gray-600">
                Watch your test run in real-time through VNC
              </p>
            </div>
            
            <div className="flex items-center space-x-3">
              {runDetails && (
                <div className="text-right">
                  <div className="text-sm text-gray-500">Status</div>
                  <div className={`font-medium ${
                    runDetails.status === 'running' ? 'text-green-600' :
                    runDetails.status === 'completed' ? 'text-blue-600' :
                    runDetails.status === 'failed' ? 'text-red-600' :
                    'text-yellow-600'
                  }`}>
                    {runDetails.status.toUpperCase()}
                  </div>
                </div>
              )}
              
              {vncStatus && !vncStatus.available && (
                <button
                  onClick={createVNCSession}
                  disabled={refreshing}
                  className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
                >
                  {refreshing ? 'Creating...' : 'Enable VNC'}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Run Info Sidebar */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg shadow-sm p-4">
              <h3 className="font-medium text-gray-900 mb-3">Run Information</h3>
              
              {runDetails && (
                <div className="space-y-3 text-sm">
                  <div>
                    <div className="text-gray-500">Run ID</div>
                    <div className="font-mono text-xs">{runDetails.id}</div>
                  </div>
                  
                  <div>
                    <div className="text-gray-500">Test ID</div>
                    <div className="font-mono text-xs">{runDetails.test_id}</div>
                  </div>
                  
                  <div>
                    <div className="text-gray-500">VNC Enabled</div>
                    <div className={runDetails.enable_vnc ? 'text-green-600' : 'text-red-600'}>
                      {runDetails.enable_vnc ? 'Yes' : 'No'}
                    </div>
                  </div>
                  
                  <div>
                    <div className="text-gray-500">Created</div>
                    <div>{new Date(runDetails.created_at).toLocaleString()}</div>
                  </div>
                  
                  {runDetails.browser_matrix && runDetails.browser_matrix.length > 0 && (
                    <div>
                      <div className="text-gray-500 mb-1">Browsers</div>
                      {runDetails.browser_matrix.map((browser, index) => (
                        <div key={index} className="text-xs bg-gray-100 rounded px-2 py-1 mb-1">
                          {browser.family} - {browser.viewport}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
            
            {/* VNC Status */}
            <div className="bg-white rounded-lg shadow-sm p-4 mt-4">
              <h3 className="font-medium text-gray-900 mb-3">VNC Status</h3>
              
              {vncStatus && (
                <div className="space-y-3 text-sm">
                  <div>
                    <div className="text-gray-500">Availability</div>
                    <div className={vncStatus.available ? 'text-green-600' : 'text-red-600'}>
                      {vncStatus.available ? 'Available' : 'Not Available'}
                    </div>
                  </div>
                  
                  <div>
                    <div className="text-gray-500">Status</div>
                    <div className="font-mono text-xs">{vncStatus.status}</div>
                  </div>
                  
                  {vncStatus.websocket_port && (
                    <div>
                      <div className="text-gray-500">WebSocket Port</div>
                      <div className="font-mono text-xs">{vncStatus.websocket_port}</div>
                    </div>
                  )}
                  
                  {vncStatus.server_running !== undefined && (
                    <div>
                      <div className="text-gray-500">Server Running</div>
                      <div className={vncStatus.server_running ? 'text-green-600' : 'text-red-600'}>
                        {vncStatus.server_running ? 'Yes' : 'No'}
                      </div>
                    </div>
                  )}
                  
                  {vncStatus.message && (
                    <div>
                      <div className="text-gray-500">Message</div>
                      <div className="text-xs">{vncStatus.message}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* VNC Viewer */}
          <div className="lg:col-span-3">
            {runDetails && !runDetails.enable_vnc ? (
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
                <div className="text-yellow-800 text-lg font-medium mb-2">
                  VNC Not Enabled
                </div>
                <div className="text-yellow-700 mb-4">
                  This test run was not configured with VNC support. 
                  To watch browser automation in real-time, enable VNC when creating the run.
                </div>
                <Link 
                  href="/runs/new"
                  className="inline-flex items-center px-4 py-2 bg-yellow-600 text-white rounded hover:bg-yellow-700"
                >
                  Create New Run with VNC
                </Link>
              </div>
            ) : vncStatus && vncStatus.available ? (
              <div className="bg-white rounded-lg shadow-sm overflow-hidden">
                <SimpleRFBVNCViewer
                  runId={typeof runId === 'string' ? runId : undefined}
                  vncPort={vncStatus.websocket_port || 6080}
                  className="w-full"
                />
              </div>
            ) : (
              <div className="bg-gray-50 border-2 border-dashed border-gray-200 rounded-lg p-6 text-center">
                <div className="text-gray-600 text-lg font-medium mb-2">
                  VNC Session Not Available
                </div>
                <div className="text-gray-500 mb-4">
                  {vncStatus?.message || 'No VNC session found for this run.'}
                </div>
                <button
                  onClick={createVNCSession}
                  disabled={refreshing}
                  className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
                >
                  {refreshing ? 'Creating Session...' : 'Create VNC Session'}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}