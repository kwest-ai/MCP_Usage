import React from 'react';
import Link from 'next/link';
import { useTests } from '@/hooks/useTests';
import { formatTimeAgo } from '@/utils/formatters';
import { cn } from '@/lib/utils';

export default function TestsPage() {
  const { data: testsData, isLoading, error } = useTests();
  const tests = testsData?.data || [];

  if (error) {
    return (
      <div className="text-center py-12">
        <div className="text-4xl mb-4">⚠️</div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Error Loading Tests</h2>
        <p className="text-gray-600 mb-4">
          {error instanceof Error ? error.message : 'Failed to load tests'}
        </p>
        <button
          onClick={() => window.location.reload()}
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700"
        >
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Tests</h1>
          <p className="mt-2 text-gray-600">
            Create and manage your automated tests
          </p>
        </div>
        <Link
          href="/tests/new"
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        >
          <span className="mr-2">➕</span>
          New Test
        </Link>
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="space-y-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="bg-white border border-gray-200 rounded-lg p-6">
              <div className="animate-pulse">
                <div className="flex items-center justify-between">
                  <div className="space-y-2">
                    <div className="h-4 bg-gray-200 rounded w-48"></div>
                    <div className="h-3 bg-gray-200 rounded w-32"></div>
                  </div>
                  <div className="h-8 bg-gray-200 rounded w-24"></div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : tests.length === 0 ? (
        <div className="text-center py-12 bg-white border border-gray-200 rounded-lg">
          <div className="text-4xl mb-4">🧪</div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">No tests yet</h3>
          <p className="text-gray-600 mb-6">
            Get started by creating your first automated test
          </p>
          <Link
            href="/tests/new"
            className="inline-flex items-center px-6 py-3 bg-blue-600 text-white text-base font-medium rounded-md hover:bg-blue-700"
          >
            <span className="mr-2">🚀</span>
            Create Your First Test
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {tests.map((test) => (
            <div
              key={test.id}
              className="bg-white border border-gray-200 rounded-lg p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex items-center justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-3">
                    <h3 className="text-lg font-medium text-gray-900 truncate">
                      <Link 
                        href={`/tests/${test.id}`}
                        className="hover:text-blue-600"
                      >
                        {test.name}
                      </Link>
                    </h3>
                    <span className={cn(
                      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium',
                      test.mode === 'compiled' && 'bg-blue-100 text-blue-800',
                      test.mode === 'manual' && 'bg-green-100 text-green-800',
                      test.mode === 'scenario' && 'bg-purple-100 text-purple-800'
                    )}>
                      {test.mode.toUpperCase()}
                    </span>
                  </div>
                  {test.description && (
                    <p className="mt-1 text-sm text-gray-600 truncate">
                      {test.description}
                    </p>
                  )}
                  <div className="mt-2 flex items-center space-x-4 text-sm text-gray-500">
                    <span>
                      {test.plan.steps.length} step{test.plan.steps.length !== 1 ? 's' : ''}
                    </span>
                    <span>•</span>
                    <span>
                      Created {formatTimeAgo(test.created_at)}
                    </span>
                    {test.updated_at !== test.created_at && (
                      <>
                        <span>•</span>
                        <span>
                          Updated {formatTimeAgo(test.updated_at)}
                        </span>
                      </>
                    )}
                  </div>
                </div>
                <div className="flex items-center space-x-2 ml-6">
                  <Link
                    href={`/tests/${test.id}`}
                    className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                  >
                    ✏️ Edit
                  </Link>
                  <button
                    onClick={() => {
                      // TODO: Implement quick run functionality
                      console.log('Run test:', test.id);
                    }}
                    className="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                  >
                    ▶️ Run
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}