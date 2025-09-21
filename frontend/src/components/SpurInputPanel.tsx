import React, { useState, useRef, useEffect } from 'react';
import { MCPTool } from '@/types';
import { spurLanguageService } from '@/services/spurLanguage';

interface SpurInputPanelProps {
  steps: MCPTool[];
  onAddStep: (step: MCPTool) => void;
  onEditStep: (index: number, step: MCPTool) => void;
  onDeleteStep: (index: number) => void;
  onExecuteStep?: (index: number) => void;
  executingStep?: number | null;
  runId?: string; // Add runId for SSE connection
  isReadOnly?: boolean;
  className?: string;
}

interface StepExecution {
  status: 'pending' | 'running' | 'completed' | 'failed';
  message?: string;
  timestamp?: string;
}

export default function SpurInputPanel({
  steps,
  onAddStep,
  onEditStep,
  onDeleteStep,
  onExecuteStep,
  executingStep,
  runId,
  isReadOnly = false,
  className = ''
}: SpurInputPanelProps) {
  const [newStepInput, setNewStepInput] = useState('');
  const [isAddingStep, setIsAddingStep] = useState(false);
  const [stepExecutions, setStepExecutions] = useState<Record<number, StepExecution>>({});
  const [executionLogs, setExecutionLogs] = useState<string[]>([]);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // SSE connection for real-time execution updates
  useEffect(() => {
    if (!runId) return;

    let eventSource: EventSource | null = null;
    
    try {
      eventSource = new EventSource(`/api/runs/${runId}/events`);
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          handleExecutionEvent(data);
        } catch (error) {
          console.error('Error parsing SSE data:', error);
        }
      };

      eventSource.onerror = (error) => {
        console.error('SSE connection error:', error);
      };
    } catch (error) {
      console.error('Failed to create SSE connection:', error);
    }

    return () => {
      if (eventSource) {
        eventSource.close();
      }
    };
  }, [runId]); // Only depend on runId

  const handleExecutionEvent = (event: any) => {
    const { type, stepIndex, status, message, timestamp } = event;
    
    if (type === 'step_execution') {
      setStepExecutions(prev => ({
        ...prev,
        [stepIndex]: {
          status,
          message: typeof message === 'string' ? message : JSON.stringify(message),
          timestamp
        }
      }));
    } else if (type === 'console_log') {
      const logMessage = typeof message === 'string' ? message : JSON.stringify(message);
      setExecutionLogs(prev => [...prev, `[${timestamp}] ${logMessage}`]);
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    const textarea = inputRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      textarea.style.height = textarea.scrollHeight + 'px';
    }
  }, [newStepInput]);

  // Convert natural language to MCP tool using enhanced service
  const convertNaturalLanguageToStep = (description: string): MCPTool => {
    return spurLanguageService.convertToMCPTool(description);
  };

  const handleAddStep = async () => {
    if (!newStepInput.trim()) return;
    
    const newStep = convertNaturalLanguageToStep(newStepInput);
    
    // Execute step immediately if we have a runId (real-time execution)
    if (runId && typeof onExecuteStep === 'function') {
      try {
        // Add step to list first
        onAddStep(newStep);
        
        // Then execute it immediately (matching SpurTest behavior)
        const stepIndex = steps.length; // This will be the index of the new step
        setStepExecutions(prev => ({
          ...prev,
          [stepIndex]: {
            status: 'running',
            message: 'Executing step...',
            timestamp: new Date().toISOString()
          }
        }));
        
        // Call the execution function
        await onExecuteStep(stepIndex);
        
      } catch (error) {
        console.error('Step execution failed:', error);
        setStepExecutions(prev => ({
          ...prev,
          [steps.length]: {
            status: 'failed',
            message: 'Execution failed',
            timestamp: new Date().toISOString()
          }
        }));
      }
    } else {
      // Just add the step without executing
      onAddStep(newStep);
    }
    
    setNewStepInput('');
    setIsAddingStep(false);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.metaKey) {
      e.preventDefault();
      // Execute immediately on Enter (matching SpurTest behavior)
      handleAddStep();
    } else if (e.key === 'Enter' && e.metaKey) {
      e.preventDefault();
      // Meta+Enter also adds step
      handleAddStep();
    }
  };

  const getStepIcon = (step: MCPTool) => {
    switch (step.tool) {
      case 'navigate': return '🌐';
      case 'clickByRole': return '👆';
      case 'fillByRole': return '✏️';
      case 'expectByRole': return '✅';
      case 'expectURL': return '🔗';
      case 'snapshotARIA': return '📸';
      default: return '⚡';
    }
  };

  const getStepDescription = (step: MCPTool) => {
    switch (step.tool) {
      case 'navigate':
        return `Go to ${step.args.url}`;
      case 'clickByRole':
        return `Click ${step.args.name}`;
      case 'fillByRole':
        return `Fill ${step.args.name} with "${step.args.value}"`;
      case 'expectByRole':
        return `Expect to see ${step.args.name}`;
      case 'expectURL':
        return `Expect URL to be ${step.args.url}`;
      case 'snapshotARIA':
        return `Take screenshot: ${step.args.label}`;
      default:
        return 'Unknown step';
    }
  };

  const getExecutionStatus = (index: number) => {
    if (executingStep === index) return 'running';
    if (stepExecutions[index]) return stepExecutions[index].status;
    return 'pending';
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'running': return '⏳';
      case 'completed': return '✅';
      case 'failed': return '❌';
      default: return '⚪';
    }
  };

  return (
    <div className={`flex flex-col h-full bg-white ${className}`}>
      {/* Steps List - Matching Screenshot Style */}
      <div className="flex-1 overflow-auto p-3 space-y-3">
        {steps.map((step, index) => {
          const status = getExecutionStatus(index);
          const isManual = !isReadOnly && typeof onExecuteStep === 'function';
          return (
            <div
              key={index}
              className={`group relative bg-white border rounded-lg p-3 transition-all duration-200 ${
                status === 'running' ? 'border-4 border-blue-500 bg-blue-50 shadow-lg' :
                status === 'completed' ? 'border-green-300 bg-green-50' :
                status === 'failed' ? 'border-red-300 bg-red-50' :
                index === 0 ? 'border-green-300 bg-green-50' : 'border-gray-200 hover:border-gray-300'
              }`}
            >
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 flex items-center justify-center w-6 h-6 rounded-full bg-green-600 text-white text-xs font-medium">
                  {index === 0 ? '✓' : index + 1}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-900 font-medium">
                    {getStepDescription(step)}
                  </p>
                  {status === 'running' && (
                    <div className="mt-2 flex items-center space-x-2">
                      <div className="animate-spin rounded-full h-3 w-3 border-2 border-blue-600 border-t-transparent"></div>
                      <span className="text-xs text-blue-600 font-semibold">Executing...</span>
                    </div>
                  )}
                  {stepExecutions[index]?.message && (
                    <div className={`mt-2 text-xs ${
                      status === 'failed' ? 'text-red-600 font-semibold' : 'text-gray-600'
                    }`}>
                      {typeof stepExecutions[index].message === 'string' 
                        ? stepExecutions[index].message 
                        : JSON.stringify(stepExecutions[index].message)}
                    </div>
                  )}
                </div>
                {!isReadOnly && (
                  <div className="flex flex-col items-end space-y-2">
                    <button
                      onClick={() => onDeleteStep(index)}
                      className="text-gray-400 hover:text-red-600 text-sm p-1"
                    >
                      ✕
                    </button>
                    {isManual && (
                      <button
                        onClick={() => onExecuteStep(index)}
                        className="text-xs px-2 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
                        disabled={status === 'running'}
                      >
                        Run
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Add Step Input - Matching Screenshot Style */}
      {!isReadOnly && (
        <div className="flex-shrink-0 p-3 border-t border-gray-200 bg-gray-50">
          {isAddingStep ? (
            <div className="space-y-3">
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 flex items-center justify-center w-6 h-6 rounded-full bg-gray-300 text-white text-xs font-medium">
                  {steps.length + 1}
                </div>
                <textarea
                  ref={inputRef}
                  value={newStepInput}
                  onChange={(e) => setNewStepInput(e.target.value)}
                  onKeyDown={handleKeyPress}
                  placeholder="Describe what you want to do... (e.g., 'Click the Get started for free button')"
                  className="flex-1 p-2 border border-gray-300 rounded-md resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                  rows={2}
                  autoFocus
                />
              </div>
              <div className="flex items-center justify-end space-x-2 ml-9">
                <button
                  onClick={() => {
                    setIsAddingStep(false);
                    setNewStepInput('');
                  }}
                  className="px-3 py-1 text-sm text-gray-600 hover:text-gray-800"
                >
                  Cancel
                </button>
                <button
                  onClick={handleAddStep}
                  disabled={!newStepInput.trim()}
                  className="px-3 py-1 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Add Step
                </button>
              </div>
            </div>
          ) : (
            <button
              onClick={() => setIsAddingStep(true)}
              className="w-full flex items-center space-x-3 p-3 border-2 border-dashed border-gray-300 rounded-md text-gray-500 hover:border-gray-400 hover:text-gray-600 transition-colors"
            >
              <div className="flex-shrink-0 flex items-center justify-center w-6 h-6 rounded-full bg-gray-300 text-white text-xs font-medium">
                +
              </div>
              <span className="text-sm">Add Test Step</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}