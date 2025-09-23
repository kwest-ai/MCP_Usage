import React, { useState } from 'react';
import { Plus, Trash2, Edit3, Zap, AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react';
import { StepStatusIcon } from './StepStatus';
import { StepTypeBadge, StepActionType } from './StepTypeIcon';
import { InstructionParser } from '@/lib/instructionParser';
import type { UIStep } from '@/types';

interface StepListProps {
  steps: UIStep[];
  onAddStep: (stepData: { instruction?: string; action?: string; params?: Record<string, unknown>; auto?: boolean }) => void;
  onDeleteStep?: (stepId: string) => void;
  onEditStep?: (stepId: string, stepData: Partial<UIStep>) => void;
  isAutoRun: boolean;
  onToggleAutoRun: (enabled: boolean) => void;
  isSessionRunning: boolean;
  session?: { session_id: string } | null;
}

export const StepList: React.FC<StepListProps> = ({
  steps,
  onAddStep,
  onDeleteStep,
  onEditStep,
  isAutoRun,
  onToggleAutoRun,
  isSessionRunning,
  session
}) => {
  const [newStepInstruction, setNewStepInstruction] = useState('');
  const [editingStepId, setEditingStepId] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(false);

  const handleAddStep = () => {
    if (!newStepInstruction.trim()) return;
    
    onAddStep({
      instruction: newStepInstruction,
      auto: isAutoRun
    });
    
    setNewStepInstruction('');
    setShowPreview(false);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleAddStep();
    }
  };

  // Parse instruction for preview
  const previewAction = newStepInstruction.trim()
    ? InstructionParser.parseInstruction(newStepInstruction)
    : null;

  return (
    <div className="h-full flex flex-col bg-gray-50">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 bg-white">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Test Steps</h2>
          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={isAutoRun}
                onChange={(e) => onToggleAutoRun(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                disabled={isSessionRunning}
              />
              Auto-run
            </label>
          </div>
        </div>
      </div>

      {/* Steps List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {steps.map((step, index) => (
          <div
            key={step.id}
            className={
              step.status === 'RUNNING' 
                ? 'relative group transition-all duration-300 transform bg-gradient-to-r from-blue-50 to-indigo-50 border-2 border-blue-400 shadow-lg scale-[1.02] ring-2 ring-blue-200 ring-opacity-50 rounded-xl p-4' 
                : step.status === 'PASSED' 
                ? 'relative group transition-all duration-300 transform bg-gradient-to-r from-green-50 to-emerald-50 border-2 border-green-400 shadow-md rounded-xl p-4' 
                : step.status === 'FAILED' 
                ? 'relative group transition-all duration-300 transform bg-gradient-to-r from-red-50 to-pink-50 border-2 border-red-400 shadow-md rounded-xl p-4' 
                : 'relative group transition-all duration-300 transform bg-white border border-gray-200 hover:border-gray-300 hover:shadow-sm rounded-xl p-4'
            }
          >
            {/* Step Number with Enhanced Status */}
            <div className="flex items-start gap-4">
              <div className="flex flex-col items-center gap-2 flex-shrink-0">
                {/* Step Number Circle */}
                <div 
                  className={
                    step.status === 'RUNNING' 
                      ? 'relative w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 bg-blue-500 text-white shadow-lg animate-pulse' 
                      : step.status === 'PASSED' 
                      ? 'relative w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 bg-green-500 text-white shadow-md' 
                      : step.status === 'FAILED' 
                      ? 'relative w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 bg-red-500 text-white shadow-md' 
                      : 'relative w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 bg-gray-100 text-gray-600 border-2 border-gray-200'
                  }
                >
                  {step.status === 'RUNNING' && (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  )}
                  {step.status === 'PASSED' && (
                    <CheckCircle2 className="w-5 h-5" />
                  )}
                  {step.status === 'FAILED' && (
                    <span className="text-xs">✕</span>
                  )}
                  {step.status === 'QUEUED' && (
                    <span>{step.ordinal}</span>
                  )}
                </div>
                
                {/* Connection Line to Next Step */}
                {index < steps.length - 1 && (
                  <div 
                    className={
                      step.status === 'PASSED' 
                        ? 'w-0.5 h-6 transition-colors duration-300 bg-green-300' 
                        : 'w-0.5 h-6 transition-colors duration-300 bg-gray-200'
                    } 
                  />
                )}
              </div>

              {/* Step Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start gap-3 mb-3">
                  {/* Step Type Badge */}
                  <div className="flex-1">
                    <StepTypeBadge 
                      action={step.action as StepActionType} 
                      size="md"
                      showLabel={true}
                    />
                  </div>
                  
                  {/* Action Buttons */}
                  <div className="flex items-center gap-1 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
                    {onEditStep && (
                      <button
                        onClick={() => setEditingStepId(editingStepId === step.id ? null : step.id)}
                        className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                        title="Edit step"
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                    )}
                    {onDeleteStep && (
                      <button
                        onClick={() => onDeleteStep(step.id)}
                        className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                        title="Delete step and all following steps"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
                
                {/* Parameters Display */}
                {Object.keys(step.params).length > 0 && (
                  <div className="bg-gradient-to-r from-gray-50 to-slate-50 rounded-xl p-4 border border-gray-100">
                    <div className="space-y-3">
                      {Object.entries(step.params).map(([key, value]) => (
                        <div key={key} className="flex items-start gap-3">
                          <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider min-w-0 flex-shrink-0 bg-white px-2 py-1 rounded-md border">
                            {key}
                          </span>
                          <span className="text-sm text-gray-900 font-mono bg-white px-3 py-2 rounded-lg border shadow-sm break-all flex-1">
                            {typeof value === 'string' ? value : JSON.stringify(value)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Add Step Input */}
      <div className="border-t border-gray-200 p-4 bg-white">
        <div className="space-y-3">
          {/* Session Warning */}
          {!session && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-md p-3">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-yellow-600" />
                <span className="text-sm font-medium text-yellow-800">Session Not Started</span>
              </div>
              <p className="text-sm text-yellow-700 mt-1">
                Start a test session to enable automatic step execution. Steps will be saved but won't run until you start the session.
              </p>
            </div>
          )}
          
          <div className="flex gap-2">
            <input
              type="text"
              value={newStepInstruction}
              onChange={(e) => {
                setNewStepInstruction(e.target.value);
                setShowPreview(e.target.value.trim().length > 0);
              }}
              onKeyPress={handleKeyPress}
              placeholder="Describe what you want to test in natural language..."
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              disabled={isSessionRunning}
            />
            <button
              onClick={handleAddStep}
              disabled={!newStepInstruction.trim() || isSessionRunning}
              className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          
          {/* Action Preview */}
          {showPreview && previewAction && (
            <div className="bg-blue-50 border border-blue-200 rounded-md p-3">
              <div className="flex items-center gap-2 mb-1">
                <Zap className="w-4 h-4 text-blue-600" />
                <span className="text-sm font-medium text-blue-900">🤖 AI will execute:</span>
              </div>
              <p className="text-sm text-blue-800 font-medium">{previewAction.description}</p>
              <p className="text-xs text-blue-600 mt-1 font-mono">
                {previewAction.action}({JSON.stringify(previewAction.params)})
              </p>
            </div>
          )}
          
          {/* Quick Suggestions */}
          {!newStepInstruction && (
            <div className="text-xs text-gray-500">
              <p className="mb-2">💡 Try natural language like:</p>
              <div className="flex flex-wrap gap-1">
                {['Go to google.com', 'Type "hello world"', 'Click search button'].map((suggestion, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      setNewStepInstruction(suggestion);
                      setShowPreview(true);
                    }}
                    className="px-2 py-1 bg-gray-100 hover:bg-gray-200 rounded text-xs transition-colors"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
