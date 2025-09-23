import React from 'react';
import { Play, RotateCcw, Square, Loader2, CheckCircle2, Clock } from 'lucide-react';

interface ControlPanelProps {
  onRunAll: () => void;
  onReset: () => void;
  onStop: () => void;
  isRunning: boolean;
  isSessionActive: boolean;
  stepCount: number;
  completedSteps: number;
}

export const ControlPanel: React.FC<ControlPanelProps> = ({
  onRunAll,
  onReset,
  onStop,
  isRunning,
  isSessionActive,
  stepCount,
  completedSteps
}) => {
  return (
    <div className="border-t border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between">
        {/* Progress Info */}
        <div className="text-sm text-gray-600">
          {stepCount > 0 ? (
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1">
                {completedSteps === stepCount && stepCount > 0 ? (
                  <CheckCircle2 className="w-4 h-4 text-green-500" />
                ) : isRunning ? (
                  <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />
                ) : (
                  <Clock className="w-4 h-4 text-gray-400" />
                )}
                <span className="font-medium">
                  {completedSteps} of {stepCount} steps completed
                </span>
              </span>
              {isRunning && (
                <span className="text-blue-600 text-xs font-medium animate-pulse">
                  Executing...
                </span>
              )}
            </div>
          ) : (
            <span>No steps added yet</span>
          )}
        </div>

        {/* Control Buttons */}
        <div className="flex items-center gap-2">
          {/* Reset Button */}
          <button
            onClick={onReset}
            disabled={isRunning || stepCount === 0}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
            title="Reset all steps"
          >
            <RotateCcw className="w-4 h-4 mr-2" />
            Reset
          </button>

          {/* Stop Button */}
          {isSessionActive && (
            <button
              onClick={onStop}
              disabled={!isSessionActive}
              className="px-4 py-2 text-sm font-medium text-red-700 bg-white border border-red-300 rounded-md hover:bg-red-50 focus:outline-none focus:ring-2 focus:ring-red-500 disabled:bg-gray-100 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
              title="Stop session"
            >
              <Square className="w-4 h-4 mr-2" />
              Stop
            </button>
          )}

          {/* Run All Button */}
          <button
            onClick={onRunAll}
            disabled={isRunning || stepCount === 0 || !isSessionActive}
            className={`
              px-6 py-2 text-sm font-medium border border-transparent rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all duration-300 flex items-center
              ${isRunning 
                ? 'text-white bg-gradient-to-r from-blue-500 to-indigo-600 shadow-lg transform scale-105 ring-2 ring-blue-200 ring-opacity-50' 
                : stepCount === 0 || !isSessionActive 
                ? 'bg-gray-300 text-gray-500 cursor-not-allowed' 
                : 'text-white bg-blue-600 hover:bg-blue-700 hover:shadow-md hover:transform hover:scale-105'
              }
            `}
            title={isRunning ? "Running..." : stepCount === 0 ? "Add steps first" : !isSessionActive ? "Start session first" : "Run all steps"}
          >
            {isRunning ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                <span className="flex items-center gap-1">
                  Running Steps
                  <span className="animate-pulse">...</span>
                </span>
              </>
            ) : completedSteps === stepCount && stepCount > 0 ? (
              <>
                <CheckCircle2 className="w-4 h-4 mr-2 text-green-200" />
                All Complete
              </>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Run All Steps
              </>
            )}
          </button>
        </div>
      </div>

      {/* Enhanced Progress Bar */}
      {stepCount > 0 && (
        <div className="mt-4 space-y-2">
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>Progress</span>
            <span>{Math.round((completedSteps / stepCount) * 100)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner">
            <div
              className={`
                h-3 rounded-full transition-all duration-500 ease-out
                ${completedSteps === stepCount && stepCount > 0 
                  ? 'bg-gradient-to-r from-green-500 to-emerald-600 shadow-lg' 
                  : isRunning 
                  ? 'bg-gradient-to-r from-blue-500 to-indigo-600 shadow-md animate-pulse' 
                  : 'bg-gradient-to-r from-blue-400 to-blue-600'
                }
              `}
              style={{ width: `${(completedSteps / stepCount) * 100}%` }}
            />
          </div>
          {isRunning && (
            <div className="flex items-center justify-center">
              <div className="flex space-x-1">
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};