import React from 'react';
import { Monitor, Smartphone, Wifi, WifiOff } from 'lucide-react';

interface BrowserViewProps {
  isConnected: boolean;
  currentUrl?: string;
  browserType: 'web' | 'mobile';
  onClose?: () => void;
}

export const BrowserView: React.FC<BrowserViewProps> = ({
  isConnected,
  currentUrl,
  browserType,
  onClose
}) => {
  return (
    <div className="h-full flex flex-col bg-white">
      {/* Enhanced Browser Header */}
      <div className="p-4 border-b border-gray-200 bg-gray-50">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
              {browserType === 'web' ? (
                <Monitor className="w-5 h-5 text-gray-600" />
              ) : (
                <Smartphone className="w-5 h-5 text-gray-600" />
              )}
              <span className="text-sm font-medium text-gray-700">
                {browserType === 'web' ? 'Web Browser' : 'Mobile Browser'}
              </span>
            </div>
            
            <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium ${
              isConnected 
                ? 'bg-green-100 text-green-700 border border-green-200' 
                : 'bg-red-100 text-red-700 border border-red-200'
            }`}>
              {isConnected ? (
                <>
                  <Wifi className="w-3 h-3" />
                  <span>Connected</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-3 h-3" />
                  <span>Disconnected</span>
                </>
              )}
            </div>
          </div>

          {onClose && (
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          )}
        </div>

        {/* Enhanced Status Bar */}
        <div className={`px-3 py-2 rounded-md text-sm ${
          isConnected 
            ? 'bg-green-50 border border-green-200 text-green-800' 
            : 'bg-gray-100 border border-gray-200 text-gray-600'
        }`}>
          {isConnected ? (
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
              <span>Browser automation engine ready • Waiting for test commands</span>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-gray-400 rounded-full"></div>
              <span>Start a test session to connect to browser automation</span>
            </div>
          )}
        </div>
      </div>

      {/* URL Bar */}
      {currentUrl && (
        <div className="p-3 border-b border-gray-200 bg-white">
          <div className="flex items-center gap-2 px-3 py-2 bg-gray-50 rounded-md">
            <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9v-9m0-9v9" />
            </svg>
            <span className="text-sm text-gray-700 font-mono">{currentUrl}</span>
          </div>
        </div>
      )}

      {/* Browser Content Area */}
      <div className="flex-1 flex items-center justify-center bg-gray-100">
        {isConnected ? (
          <div className="text-center p-8">
            <div className="w-16 h-16 mx-auto mb-4 bg-blue-100 rounded-full flex items-center justify-center">
              {browserType === 'web' ? (
                <Monitor className="w-8 h-8 text-blue-600" />
              ) : (
                <Smartphone className="w-8 h-8 text-blue-600" />
              )}
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Browser Session Active
            </h3>
            <p className="text-gray-600 max-w-md">
              Spurtest is waiting for your instruction. Add test steps to see the browser in action.
            </p>
            {currentUrl && (
              <p className="text-sm text-gray-500 mt-2">
                Current page: {currentUrl}
              </p>
            )}
          </div>
        ) : (
          <div className="text-center p-8">
            <div className="w-16 h-16 mx-auto mb-4 bg-gray-100 rounded-full flex items-center justify-center">
              <WifiOff className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Not Connected
            </h3>
            <p className="text-gray-600 max-w-md">
              Start a test session to connect to the browser automation engine.
            </p>
          </div>
        )}
      </div>

      {/* Browser Controls Footer */}
      <div className="border-t border-gray-200 bg-gray-50 p-3">
        <div className="flex items-center justify-center gap-4 text-xs text-gray-500">
          <span>Powered by Playwright</span>
          <span>•</span>
          <span>Real browser automation</span>
        </div>
      </div>
    </div>
  );
};