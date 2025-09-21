import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import Layout from '@/components/Layout';
import dynamic from 'next/dynamic';
import RunTimeline from '@/components/RunTimeline';
import VNCStatus from '@/components/VNCStatus';
import { Run, RunStatus, AuditEvent, Artifact } from '@/types';
import { useRun, useRunEvents } from '@/hooks/useRuns';

const VNCViewer = dynamic(() => import('@/components/VNCViewer'), {
  ssr: false,
  loading: () => <div>Loading VNC viewer...</div>
});

const getStatusColor = (status: RunStatus) => {
  switch (status) {
    case 'passed': return 'text-green-600 bg-green-100';
    case 'failed': return 'text-red-600 bg-red-100';
    case 'running': return 'text-blue-600 bg-blue-100';
    case 'queued': return 'text-yellow-600 bg-yellow-100';
    case 'cancelled': return 'text-gray-600 bg-gray-100';
    default: return 'text-gray-600 bg-gray-100';
  }
};

const formatDuration = (duration?: number) => {
  if (!duration) return '-';
  const minutes = Math.floor(duration / 60);
  const seconds = duration % 60;
  return `${minutes}:${seconds.toString().padStart(2, '0')}`;
};

export default function RunDetailPage() {
  const router = useRouter();
  const { id } = router.query;
  const runId = typeof id === 'string' ? id : '';
  
  const { data: run, isLoading, error } = useRun(runId);
  const { data: events } = useRunEvents(runId);
  
  const [activeTab, setActiveTab] = useState<'timeline' | 'vnc' | 'artifacts' | 'logs'>('timeline');

  if (isLoading) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="flex items-center justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
              <span className="ml-3 text-gray-600">Loading run details...</span>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  if (error || !run) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="bg-red-50 border border-red-200 rounded-md p-4">
              <h3 className="text-lg font-medium text-red-800">Run Not Found</h3>
              <p className="mt-2 text-red-700">
                {error?.message || 'The requested test run could not be found.'}
              </p>
              <div className="mt-4">
                <Link
                  href="/runs"
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                >
                  Back to Runs
                </Link>
              </div>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center space-x-4">
                  <Link
                    href="/runs"
                    className="text-gray-500 hover:text-gray-700"
                  >
                    ← Back to Runs
                  </Link>
                </div>
                <h1 className="mt-2 text-3xl font-bold text-gray-900">
                  {run.test_name || 'Test Run'}
                </h1>
                <div className="mt-2 flex items-center space-x-4">
                  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(run.status)}`}>
                    {run.status}
                  </span>
                  <span className="text-sm text-gray-500">
                    Run ID: {run.id}
                  </span>
                  <span className="text-sm text-gray-500">
                    Duration: {formatDuration(run.duration)}
                  </span>
                  <span className="text-sm text-gray-500">
                    Started: {new Date(run.started_at).toLocaleString()}
                  </span>
                </div>
              </div>
              {run.status === 'running' && (
                <div className="flex items-center space-x-2">
                  <div className="animate-pulse h-2 w-2 bg-blue-500 rounded-full"></div>
                  <span className="text-sm text-blue-600 font-medium">Live</span>
                </div>
              )}
            </div>
          </div>

          {/* Error Message */}
          {run.status === 'failed' && run.error_message && (
            <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
              <h3 className="text-sm font-medium text-red-800">Error Details</h3>
              <div className="mt-2 text-sm text-red-700">
                <p>{run.error_message}</p>
              </div>
            </div>
          )}

          {/* Tabs */}
          <div className="border-b border-gray-200 mb-6">
            <nav className="-mb-px flex space-x-8">
              {[
                { id: 'timeline', name: 'Timeline', icon: '📋' },
                { id: 'vnc', name: 'Browser View', icon: '🖥️' },
                { id: 'artifacts', name: 'Artifacts', icon: '📎' },
                { id: 'logs', name: 'Logs', icon: '📝' }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`whitespace-nowrap py-2 px-1 border-b-2 font-medium text-sm ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <span className="mr-2">{tab.icon}</span>
                  {tab.name}
                </button>
              ))}
            </nav>
          </div>

          {/* Tab Content */}
          <div className="bg-white rounded-lg shadow">
            {activeTab === 'timeline' && (
              <div className="p-6">
                <h2 className="text-lg font-medium text-gray-900 mb-4">Execution Timeline</h2>
                <RunTimeline 
                  runId={run.id}
                />
              </div>
            )}

            {activeTab === 'vnc' && (
              <div className="p-6">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-lg font-medium text-gray-900">Browser View</h2>
                  <VNCStatus />
                </div>
                <div className="border rounded-lg overflow-hidden">
                  <VNCViewer runId={run.id} />
                </div>
              </div>
            )}

            {activeTab === 'artifacts' && (
              <div className="p-6">
                <h2 className="text-lg font-medium text-gray-900 mb-4">Artifacts</h2>
                <div className="text-gray-500 text-center py-8">
                  Artifacts feature coming soon...
                  <br />
                  <span className="text-sm">Screenshots, videos, and trace files will appear here</span>
                </div>
              </div>
            )}

            {activeTab === 'logs' && (
              <div className="p-6">
                <h2 className="text-lg font-medium text-gray-900 mb-4">Execution Logs</h2>
                <div className="bg-gray-900 text-green-400 p-4 rounded-md font-mono text-sm max-h-96 overflow-y-auto">
                  {events && events.length > 0 ? (
                    events.map((event: AuditEvent, index: number) => (
                      <div key={index} className="mb-1">
                        <span className="text-gray-400">[{new Date(event.timestamp).toLocaleTimeString()}]</span>
                        <span className="ml-2">{event.event_type}:</span>
                        <span className="ml-2">{event.message || JSON.stringify(event.data)}</span>
                      </div>
                    ))
                  ) : (
                    <div className="text-gray-500">No logs available</div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}