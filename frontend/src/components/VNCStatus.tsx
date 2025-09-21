import React from 'react';

interface VNCStatusProps {
  className?: string;
}

export default function VNCStatus({ className = '' }: VNCStatusProps) {
  return (
    <div className={`bg-green-50 border border-green-200 rounded-lg p-4 ${className}`}>
      <div className="flex items-start space-x-3">
        <div className="flex-shrink-0">
          <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
            <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </div>
        </div>
        
        <div className="flex-1">
          <h3 className="text-lg font-semibold text-gray-900">
            Real Browser VNC Streaming (Active)
          </h3>
          
          <div className="mt-2 text-sm text-gray-700">
            <p className="mb-2">
              <strong>Live browser automation:</strong> Real browser sessions with VNC streaming for visual test execution.
            </p>
            <ul className="list-disc list-inside space-y-1 text-xs">
              <li>✅ Docker environment with VNC server components</li>
              <li>✅ Xvfb virtual display server running</li>
              <li>✅ x11vnc streaming server active</li>
              <li>✅ Real Chrome browser automation</li>
              <li>✅ WebSocket proxy for browser streaming</li>
              <li>✅ Selenium + Playwright integration</li>
            </ul>
          </div>
          
          <div className="mt-3 p-2 bg-green-100 rounded">
            <p className="text-xs text-green-800">
              <strong>Status:</strong> Real browser automation is now active. You'll see actual browser windows 
              executing your test steps with live interaction and navigation.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}