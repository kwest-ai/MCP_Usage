import React from 'react';
import { useTests } from '@/hooks/useTests';
import { useRuns } from '@/hooks/useRuns';
import { formatTimeAgo, calculateSuccessRate, formatDuration } from '@/utils/formatters';
import StatusBadge from '@/components/StatusBadge';
import Link from 'next/link';

interface DashboardCardProps {
  title: string;
  value: string | number;
  icon: string;
  description?: string;
  loading?: boolean;
}

const DashboardCard: React.FC<DashboardCardProps> = ({ 
  title, 
  value, 
  icon, 
  description, 
  loading = false 
}) => {
  if (loading) {
    return (
      <div className="bg-white overflow-hidden shadow-sm rounded-lg border">
        <div className="p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-gray-200 rounded animate-pulse" />
            </div>
            <div className="ml-5 w-0 flex-1">
              <div className="h-4 bg-gray-200 rounded animate-pulse mb-2" />
              <div className="h-8 bg-gray-200 rounded animate-pulse" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white overflow-hidden shadow-sm rounded-lg border">
      <div className="p-6">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <span className="text-2xl">{icon}</span>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">
                {title}
              </dt>
              <dd className="text-3xl font-semibold text-gray-900">
                {value}
              </dd>
              {description && (
                <dd className="text-sm text-gray-600">
                  {description}
                </dd>
              )}
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
};

export default function Dashboard() {
  const { data: testsData, isLoading: testsLoading } = useTests();
  const { data: runsData, isLoading: runsLoading } = useRuns({ limit: 10 });

  const tests = testsData?.data || [];
  const runs = runsData?.data || [];
  const recentRuns = runs.slice(0, 5);

  const stats = {
    totalTests: tests.length,
    totalRuns: runs.length,
    successRate: calculateSuccessRate(runs),
    activeRuns: runs.filter(run => run.status === 'running').length,
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-2 text-gray-600">
          Overview of your test automation activities
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <DashboardCard
          title="Total Tests"
          value={stats.totalTests}
          icon="🧪"
          description={`${stats.totalTests} test${stats.totalTests !== 1 ? 's' : ''} created`}
          loading={testsLoading}
        />
        <DashboardCard
          title="Total Runs"
          value={stats.totalRuns}
          icon="▶️"
          description={`${stats.totalRuns} execution${stats.totalRuns !== 1 ? 's' : ''} performed`}
          loading={runsLoading}
        />
        <DashboardCard
          title="Success Rate"
          value={`${stats.successRate}%`}
          icon="📈"
          description="Based on recent runs"
          loading={runsLoading}
        />
        <DashboardCard
          title="Active Runs"
          value={stats.activeRuns}
          icon="🏃"
          description={`${stats.activeRuns} currently running`}
          loading={runsLoading}
        />
      </div>

      {/* Recent Runs Table */}
      <div className="bg-white shadow-sm rounded-lg border">
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-medium text-gray-900">Recent Runs</h2>
            <Link 
              href="/runs"
              className="text-blue-600 hover:text-blue-500 text-sm font-medium"
            >
              View all →
            </Link>
          </div>
        </div>
        
        {runsLoading ? (
          <div className="p-6">
            <div className="space-y-4">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="flex items-center space-x-4">
                  <div className="w-20 h-6 bg-gray-200 rounded animate-pulse" />
                  <div className="flex-1 h-4 bg-gray-200 rounded animate-pulse" />
                  <div className="w-24 h-4 bg-gray-200 rounded animate-pulse" />
                  <div className="w-16 h-4 bg-gray-200 rounded animate-pulse" />
                </div>
              ))}
            </div>
          </div>
        ) : recentRuns.length === 0 ? (
          <div className="p-6 text-center">
            <div className="text-4xl mb-4">🎬</div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No runs yet</h3>
            <p className="text-gray-600 mb-4">Start by creating and running your first test</p>
            <Link
              href="/tests"
              className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700"
            >
              Create Test
            </Link>
          </div>
        ) : (
          <div className="overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Run ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Test
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Started
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {recentRuns.map((run) => (
                  <tr key={run.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                      <Link 
                        href={`/runs/${run.id}`}
                        className="text-blue-600 hover:text-blue-500"
                      >
                        {run.id.slice(0, 8)}...
                      </Link>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      <Link
                        href={`/tests/${run.test_id}`}
                        className="text-blue-600 hover:text-blue-500"
                      >
                        {run.test_name || `Test ${run.test_id.slice(0, 8)}`}
                      </Link>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <StatusBadge status={run.status} size="sm" />
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {run.duration ? formatDuration(run.duration) : '-'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatTimeAgo(run.started_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="bg-white shadow-sm rounded-lg border">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-medium text-gray-900">Quick Actions</h2>
        </div>
        <div className="p-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Link
              href="/tests/new"
              className="relative rounded-lg border border-gray-300 bg-white px-6 py-5 shadow-sm flex items-center space-x-3 hover:border-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            >
              <div className="flex-shrink-0">
                <span className="text-2xl">➕</span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900">Create New Test</p>
                <p className="text-sm text-gray-500">Build a new test from scratch</p>
              </div>
            </Link>

            <Link
              href="/tests"
              className="relative rounded-lg border border-gray-300 bg-white px-6 py-5 shadow-sm flex items-center space-x-3 hover:border-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            >
              <div className="flex-shrink-0">
                <span className="text-2xl">📋</span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900">Manage Tests</p>
                <p className="text-sm text-gray-500">View and edit existing tests</p>
              </div>
            </Link>

            <Link
              href="/runs"
              className="relative rounded-lg border border-gray-300 bg-white px-6 py-5 shadow-sm flex items-center space-x-3 hover:border-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            >
              <div className="flex-shrink-0">
                <span className="text-2xl">📊</span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900">View All Runs</p>
                <p className="text-sm text-gray-500">Browse execution history</p>
              </div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}