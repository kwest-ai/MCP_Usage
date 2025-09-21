import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import Layout from '@/components/Layout';
import { Project } from '@/types';
import { useProject } from '@/hooks/useProjects';

export default function ProjectDetailPage() {
  const router = useRouter();
  const { id } = router.query;
  const projectId = typeof id === 'string' ? id : '';
  
  const { data: project, isLoading, error } = useProject(projectId);

  if (error) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="bg-red-50 border border-red-200 rounded-md p-4">
              <h3 className="text-lg font-medium text-red-800">Error Loading Project</h3>
              <p className="mt-2 text-red-700">
                {error instanceof Error ? error.message : 'Failed to load project'}
              </p>
              <div className="mt-4">
                <Link
                  href="/projects"
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                >
                  Back to Projects
                </Link>
              </div>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  if (isLoading) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="text-center py-12">
              <div className="text-gray-500">Loading project...</div>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  if (!project) {
    return (
      <Layout>
        <div className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-7xl mx-auto">
            <div className="bg-red-50 border border-red-200 rounded-md p-4">
              <h3 className="text-lg font-medium text-red-800">Project Not Found</h3>
              <p className="mt-2 text-red-700">
                The requested project could not be found.
              </p>
              <div className="mt-4">
                <Link
                  href="/projects"
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                >
                  Back to Projects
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
                    href="/projects"
                    className="text-gray-500 hover:text-gray-700"
                  >
                    ← Back to Projects
                  </Link>
                </div>
                <h1 className="mt-2 text-3xl font-bold text-gray-900">
                  {project.name}
                </h1>
                <p className="mt-2 text-gray-600">
                  {project.description || 'No description provided'}
                </p>
                <div className="mt-2 text-sm text-gray-500">
                  Project ID: {project.id}
                </div>
              </div>
              <div className="flex items-center space-x-3">
                <Link
                  href={`/tests/new?project_id=${project.id}`}
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                >
                  New Test
                </Link>
              </div>
            </div>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                    <span className="text-blue-600 font-semibold">T</span>
                  </div>
                </div>
                <div className="ml-4">
                  <div className="text-sm font-medium text-gray-500">Total Tests</div>
                  <div className="text-2xl font-bold text-gray-900">
                    {project.stats?.total_tests || 0}
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                    <span className="text-green-600 font-semibold">R</span>
                  </div>
                </div>
                <div className="ml-4">
                  <div className="text-sm font-medium text-gray-500">Total Runs</div>
                  <div className="text-2xl font-bold text-gray-900">
                    {project.stats?.total_runs || 0}
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-purple-100 rounded-full flex items-center justify-center">
                    <span className="text-purple-600 font-semibold">%</span>
                  </div>
                </div>
                <div className="ml-4">
                  <div className="text-sm font-medium text-gray-500">Success Rate</div>
                  <div className="text-2xl font-bold text-gray-900">
                    {project.stats?.success_rate ? `${project.stats.success_rate.toFixed(1)}%` : '-'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Tests Section */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-lg font-medium text-gray-900">Tests</h2>
            </div>
            <div className="p-6">
              <div className="text-center py-12">
                <div className="text-gray-400 text-sm mb-4">
                  No tests in this project yet
                </div>
                <Link
                  href={`/tests/new?project_id=${project.id}`}
                  className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
                >
                  Create Your First Test
                </Link>
              </div>
            </div>
          </div>

          {/* Recent Runs Section */}
          <div className="mt-8 bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-lg font-medium text-gray-900">Recent Runs</h2>
            </div>
            <div className="p-6">
              <div className="text-center py-12">
                <div className="text-gray-400 text-sm">
                  No test runs yet
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}