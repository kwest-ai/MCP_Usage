import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import Layout from '@/components/Layout';
import { Run, RunStatus } from '@/types';
import { useRuns } from '@/hooks/useRuns';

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

export default function RunsPage() {
  const router = useRouter();
  const { data: runsResponse, isLoading, error, refetch } = useRuns();
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<RunStatus | 'all'>('all');

  const runs = runsResponse?.data || [];

  const filteredRuns = runs.filter((run: Run) => {
    const matchesSearch = run.test_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         run.id.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || run.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (isLoading) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="flex items-center justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
              <span className="ml-3 text-gray-600">Loading runs...</span>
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
                <h1 className="text-3xl font-bold text-gray-900">Test Runs</h1>
                <p className="mt-2 text-gray-600">
                  Monitor and review your test execution results
                </p>
              </div>
              <Link
                href="/tests/new"
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                New Test
              </Link>
            </div>
          </div>

          {/* Filters */}
          <div className="mb-6 grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <input
                type="text"
                placeholder="Search runs by test name or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <div>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value as RunStatus | 'all')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="all">All Statuses</option>
                <option value="queued">Queued</option>
                <option value="running">Running</option>
                <option value="passed">Passed</option>
                <option value="failed">Failed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
          </div>

          {/* Error State */}
          {error && (
            <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">Error Loading Runs</h3>
                  <div className="mt-2 text-sm text-red-700">
                    <p>{error?.message || 'Failed to load runs'}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Runs Table */}
          <div className="bg-white shadow overflow-hidden sm:rounded-md">
            {filteredRuns.length === 0 ? (
              <div className="text-center py-12">
                <div className="text-gray-400 text-sm">
                  {runs.length === 0 ? 'No test runs found' : 'No runs match your filters'}
                </div>
                {runs.length === 0 && (
                  <Link
                    href="/tests/new"
                    className="mt-4 inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                  >
                    Create Your First Test
                  </Link>
                )}
              </div>
            ) : (
              <ul className="divide-y divide-gray-200">
                {filteredRuns.map((run) => (
                  <li key={run.id}>
                    <div className="block hover:bg-gray-50 px-4 py-4 sm:px-6">
                      <div className="flex items-center justify-between">
                        <Link href={`/runs/${run.id}`} className="flex items-center flex-1">
                          <div className="flex-shrink-0">
                            <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(run.status)}`}>
                              {run.status}
                            </span>
                          </div>
                          <div className="ml-4 flex-1">
                            <div className="flex items-center justify-between">
                              <div>
                                <div className="text-sm font-medium text-gray-900">
                                  {run.test_name || 'Unnamed Test'}
                                </div>
                                <div className="text-sm text-gray-500">
                                  Run ID: {run.id}
                                </div>
                              </div>
                              <div className="flex items-center space-x-4 text-sm text-gray-500">
                                {run.enable_vnc && (
                                  <div className="flex items-center">
                                    <div className="w-2 h-2 bg-green-500 rounded-full mr-1" />
                                    <span className="text-green-600 text-xs">VNC</span>
                                  </div>
                                )}
                                <div>
                                  Duration: {formatDuration(run.duration)}
                                </div>
                                <div>
                                  {new Date(run.started_at).toLocaleString()}
                                </div>
                              </div>
                            </div>
                          </div>
                        </Link>
                        
                        <div className="ml-4 flex items-center space-x-2">
                          <Link
                            href={`/runs/${run.id}`}
                            className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                          >
                            View
                          </Link>
                          
                          {run.enable_vnc && (
                            <Link
                              href={`/runs/vnc?runId=${run.id}`}
                              className="text-green-600 hover:text-green-700 text-sm font-medium"
                            >
                              Watch Live
                            </Link>
                          )}
                        </div>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}