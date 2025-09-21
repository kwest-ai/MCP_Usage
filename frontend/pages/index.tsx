import React from 'react';
import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="text-center mb-8">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          🤖 Test Automation Platform
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          Create, run, and monitor browser automation tests with live VNC viewing
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto">
        {/* Create Tests */}
        <Link href="/tests/new" className="block">
          <div className="bg-white p-6 rounded-lg shadow-md border-2 border-transparent hover:border-blue-500 transition-colors">
            <div className="text-center">
              <div className="text-4xl mb-4">🧪</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Create Tests</h3>
              <p className="text-gray-600">
                Build browser automation tests using natural language descriptions
              </p>
            </div>
          </div>
        </Link>

        {/* View Tests */}
        <Link href="/tests" className="block">
          <div className="bg-white p-6 rounded-lg shadow-md border-2 border-transparent hover:border-green-500 transition-colors">
            <div className="text-center">
              <div className="text-4xl mb-4">📋</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">View Tests</h3>
              <p className="text-gray-600">
                Browse and manage your existing automation test library
              </p>
            </div>
          </div>
        </Link>

        {/* Run History */}
        <Link href="/runs" className="block">
          <div className="bg-white p-6 rounded-lg shadow-md border-2 border-transparent hover:border-purple-500 transition-colors">
            <div className="text-center">
              <div className="text-4xl mb-4">▶️</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Run History</h3>
              <p className="text-gray-600">
                Monitor test executions and view detailed results
              </p>
            </div>
          </div>
        </Link>
      </div>

      {/* VNC Integration Section */}
      <div className="mt-12 bg-blue-50 p-8 rounded-lg max-w-4xl mx-auto">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-blue-900 mb-4">
            🖥️ Live Browser Automation with VNC
          </h2>
          <p className="text-blue-700 mb-6">
            Watch your tests run in real-time with our fullscreen VNC integration.
            Create tests and see browser automation happen live!
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white p-4 rounded-lg">
              <h4 className="font-semibold text-gray-900 mb-2">✅ Fullscreen Browser</h4>
              <p className="text-gray-600 text-sm">
                Chromium runs in fullscreen mode covering the entire VNC display
              </p>
            </div>
            <div className="bg-white p-4 rounded-lg">
              <h4 className="font-semibold text-gray-900 mb-2">🔄 Real-time Viewing</h4>
              <p className="text-gray-600 text-sm">
                Watch tests execute live with immediate visual feedback
              </p>
            </div>
          </div>
          <Link 
            href="/tests/new" 
            className="inline-block mt-6 bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 transition-colors"
          >
            Create Your First VNC Test →
          </Link>
        </div>
      </div>

      {/* Quick Status */}
      <div className="mt-8 text-center">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto">
          <div className="bg-green-100 p-4 rounded-lg">
            <div className="text-green-800 font-medium">✅ Backend API</div>
            <div className="text-green-600 text-sm">Running on :8080</div>
          </div>
          <div className="bg-green-100 p-4 rounded-lg">
            <div className="text-green-800 font-medium">✅ VNC Server</div>
            <div className="text-green-600 text-sm">Running on :6080</div>
          </div>
          <div className="bg-green-100 p-4 rounded-lg">
            <div className="text-green-800 font-medium">✅ Frontend</div>
            <div className="text-green-600 text-sm">Running on :3000</div>
          </div>
        </div>
      </div>
    </div>
  );
}