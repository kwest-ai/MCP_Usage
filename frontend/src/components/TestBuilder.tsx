import React, { useState, useCallback } from 'react';
import { Test, MCPTool, CompiledPlan } from '@/types';
import { validateMCPTool } from '@/utils/validators';
import { cn } from '@/lib/utils';

export interface TestBuilderProps {
  test?: Test;
  plan?: CompiledPlan;
  onChange?: (plan: CompiledPlan) => void;
  onSave?: (updatedTest: Partial<Test>) => Promise<boolean | undefined>;
  onSaveAndRun?: (updatedTest: Partial<Test>) => Promise<void>;
  onPlanUpdate?: (newPlan: CompiledPlan) => void;
  saving?: boolean;
  running?: boolean;
  isReadOnly?: boolean;
  className?: string;
}

interface StepFormProps {
  step: MCPTool;
  index: number;
  onUpdate: (index: number, step: MCPTool) => void;
  onDelete: (index: number) => void;
  onMoveUp: (index: number) => void;
  onMoveDown: (index: number) => void;
  isFirst: boolean;
  isLast: boolean;
  isReadOnly?: boolean;
}

const TOOL_OPTIONS = [
  { value: 'navigate', label: 'Navigate to URL', icon: '🌐' },
  { value: 'fillByRole', label: 'Fill Input Field', icon: '✏️' },
  { value: 'clickByRole', label: 'Click Element', icon: '👆' },
  { value: 'expectByRole', label: 'Expect Element', icon: '👁️' },
  { value: 'expectURL', label: 'Expect URL', icon: '🔗' },
  { value: 'snapshotARIA', label: 'Take Screenshot', icon: '📷' },
] as const;

const ROLE_OPTIONS = [
  'button', 'link', 'textbox', 'combobox', 'listbox', 'checkbox',
  'radio', 'tab', 'tabpanel', 'dialog', 'alert', 'heading',
  'img', 'region', 'article', 'main', 'navigation', 'banner',
  'contentinfo', 'complementary', 'form', 'search'
];

const StepForm: React.FC<StepFormProps> = ({
  step,
  index,
  onUpdate,
  onDelete,
  onMoveUp,
  onMoveDown,
  isFirst,
  isLast,
  isReadOnly = false
}) => {
  const [errors, setErrors] = useState<Record<string, string>>({});

  const toolOption = TOOL_OPTIONS.find(opt => opt.value === step.tool);

  const validateAndUpdate = useCallback((updatedStep: MCPTool) => {
    const validation = validateMCPTool(updatedStep);
    setErrors(validation.errors);
    onUpdate(index, updatedStep);
  }, [index, onUpdate]);

  const handleToolChange = (newTool: string) => {
    const newStep = createNewStep(newTool as MCPTool['tool']);
    validateAndUpdate(newStep);
  };

  const handleArgChange = (key: string, value: string) => {
    const updatedStep = {
      ...step,
      args: { ...step.args, [key]: value }
    } as MCPTool;
    validateAndUpdate(updatedStep);
  };

  const renderArgsForm = () => {
    switch (step.tool) {
      case 'navigate':
        return (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                URL
              </label>
              <input
                type="url"
                value={step.args.url || ''}
                onChange={(e) => handleArgChange('url', e.target.value)}
                placeholder="https://example.com"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.url ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.url && (
                <p className="mt-1 text-sm text-red-600">{errors.url}</p>
              )}
            </div>
          </div>
        );

      case 'fillByRole':
        return (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Element Role
              </label>
              <select
                value={step.args.role || ''}
                onChange={(e) => handleArgChange('role', e.target.value)}
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.role ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              >
                <option value="">Select role...</option>
                {ROLE_OPTIONS.map(role => (
                  <option key={role} value={role}>{role}</option>
                ))}
              </select>
              {errors.role && (
                <p className="mt-1 text-sm text-red-600">{errors.role}</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Element Name/Label
              </label>
              <input
                type="text"
                value={step.args.name || ''}
                onChange={(e) => handleArgChange('name', e.target.value)}
                placeholder="Email"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.name ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.name && (
                <p className="mt-1 text-sm text-red-600">{errors.name}</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Value to Fill
              </label>
              <input
                type="text"
                value={step.args.value || ''}
                onChange={(e) => handleArgChange('value', e.target.value)}
                placeholder="user@example.com"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.value ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.value && (
                <p className="mt-1 text-sm text-red-600">{errors.value}</p>
              )}
            </div>
          </div>
        );

      case 'clickByRole':
      case 'expectByRole':
        return (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Element Role
              </label>
              <select
                value={step.args.role || ''}
                onChange={(e) => handleArgChange('role', e.target.value)}
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.role ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              >
                <option value="">Select role...</option>
                {ROLE_OPTIONS.map(role => (
                  <option key={role} value={role}>{role}</option>
                ))}
              </select>
              {errors.role && (
                <p className="mt-1 text-sm text-red-600">{errors.role}</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Element Name/Label
              </label>
              <input
                type="text"
                value={step.args.name || ''}
                onChange={(e) => handleArgChange('name', e.target.value)}
                placeholder="Submit Button"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.name ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.name && (
                <p className="mt-1 text-sm text-red-600">{errors.name}</p>
              )}
            </div>
          </div>
        );

      case 'expectURL':
        return (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Expected URL
              </label>
              <input
                type="url"
                value={step.args.url || ''}
                onChange={(e) => handleArgChange('url', e.target.value)}
                placeholder="https://example.com/success"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.url ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.url && (
                <p className="mt-1 text-sm text-red-600">{errors.url}</p>
              )}
            </div>
          </div>
        );

      case 'snapshotARIA':
        return (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Screenshot Label
              </label>
              <input
                type="text"
                value={step.args.label || ''}
                onChange={(e) => handleArgChange('label', e.target.value)}
                placeholder="Login page loaded"
                disabled={isReadOnly}
                className={cn(
                  'w-full px-3 py-2 border rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
                  errors.label ? 'border-red-300' : 'border-gray-300',
                  isReadOnly && 'bg-gray-50'
                )}
              />
              {errors.label && (
                <p className="mt-1 text-sm text-red-600">{errors.label}</p>
              )}
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-3">
          <span className="flex items-center justify-center w-8 h-8 bg-blue-100 text-blue-800 rounded-full text-sm font-medium">
            {index + 1}
          </span>
          <div className="flex items-center space-x-2">
            <span className="text-lg">{toolOption?.icon}</span>
            <select
              value={step.tool}
              onChange={(e) => handleToolChange(e.target.value)}
              disabled={isReadOnly}
              className={cn(
                'text-sm font-medium border-none bg-transparent focus:ring-0 focus:border-none',
                isReadOnly && 'cursor-default'
              )}
            >
              {TOOL_OPTIONS.map(option => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {!isReadOnly && (
          <div className="flex items-center space-x-1">
            <button
              onClick={() => onMoveUp(index)}
              disabled={isFirst}
              className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
              title="Move up"
            >
              ↑
            </button>
            <button
              onClick={() => onMoveDown(index)}
              disabled={isLast}
              className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
              title="Move down"
            >
              ↓
            </button>
            <button
              onClick={() => onDelete(index)}
              className="p-1 text-red-400 hover:text-red-600 ml-2"
              title="Delete step"
            >
              🗑️
            </button>
          </div>
        )}
      </div>

      {renderArgsForm()}
    </div>
  );
};

export const TestBuilder: React.FC<TestBuilderProps> = ({
  test,
  plan: externalPlan,
  onChange,
  onSave,
  onSaveAndRun,
  onPlanUpdate,
  saving = false,
  running = false,
  isReadOnly = false,
  className
}) => {
  // Use test plan if available, otherwise use external plan or default
  const currentPlan = test?.plan || externalPlan || {
    schema: 'compiled_plan@1' as const,
    steps: [],
    assertions: [],
    meta: {}
  };

  const [testName, setTestName] = useState(test?.name || '');
  const [testDescription, setTestDescription] = useState(test?.description || '');

  const handlePlanChange = useCallback((newPlan: CompiledPlan) => {
    onChange?.(newPlan);
    onPlanUpdate?.(newPlan);
  }, [onChange, onPlanUpdate]);

  const handleSave = async () => {
    if (onSave) {
      await onSave({
        name: testName,
        description: testDescription,
        plan: currentPlan
      });
    }
  };

  const handleSaveAndRun = async () => {
    if (onSaveAndRun) {
      await onSaveAndRun({
        name: testName,
        description: testDescription,
        plan: currentPlan
      });
    }
  };

  const updateStep = useCallback((index: number, step: MCPTool) => {
    const newSteps = [...currentPlan.steps];
    newSteps[index] = step;
    const newPlan = { ...currentPlan, steps: newSteps };
    handlePlanChange(newPlan);
  }, [currentPlan, handlePlanChange]);

  const deleteStep = useCallback((index: number) => {
    const newSteps = currentPlan.steps.filter((_, i) => i !== index);
    const newPlan = { ...currentPlan, steps: newSteps };
    handlePlanChange(newPlan);
  }, [currentPlan, handlePlanChange]);

  const moveStep = useCallback((fromIndex: number, toIndex: number) => {
    const newSteps = [...currentPlan.steps];
    const [movedStep] = newSteps.splice(fromIndex, 1);
    newSteps.splice(toIndex, 0, movedStep);
    const newPlan = { ...currentPlan, steps: newSteps };
    handlePlanChange(newPlan);
  }, [currentPlan, handlePlanChange]);

  const addStep = useCallback((tool: MCPTool['tool']) => {
    const newStep = createNewStep(tool);
    const newPlan = { ...currentPlan, steps: [...currentPlan.steps, newStep] };
    handlePlanChange(newPlan);
  }, [currentPlan, handlePlanChange]);

  return (
    <div className={cn('space-y-6', className)}>
      {/* Test Metadata (when editing a test) */}
      {test && (onSave || onSaveAndRun) && (
        <div className="space-y-4 pb-6 border-b border-gray-200">
          <div>
            <label htmlFor="testName" className="block text-sm font-medium text-gray-700 mb-1">
              Test Name
            </label>
            <input
              type="text"
              id="testName"
              value={testName}
              onChange={(e) => setTestName(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Enter test name..."
            />
          </div>
          
          <div>
            <label htmlFor="testDescription" className="block text-sm font-medium text-gray-700 mb-1">
              Description
            </label>
            <textarea
              id="testDescription"
              value={testDescription}
              onChange={(e) => setTestDescription(e.target.value)}
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Describe what this test does..."
            />
          </div>

          {/* Action buttons */}
          <div className="flex items-center space-x-3">
            {onSave && (
              <button
                onClick={handleSave}
                disabled={saving || running}
                className="flex items-center space-x-2 px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {saving && (
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                )}
                <span>Save Test</span>
              </button>
            )}
            
            {onSaveAndRun && (
              <button
                onClick={handleSaveAndRun}
                disabled={saving || running}
                className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {running && (
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                )}
                <span>{running ? 'Starting Test...' : 'Save and Run Test'}</span>
              </button>
            )}
          </div>
        </div>
      )}

      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900">Test Steps</h3>
        {!isReadOnly && (
          <div className="relative">
            <select
              onChange={(e) => {
                if (e.target.value) {
                  addStep(e.target.value as MCPTool['tool']);
                  e.target.value = '';
                }
              }}
              className="appearance-none bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
            >
              <option value="">+ Add Step</option>
              {TOOL_OPTIONS.map(option => (
                <option key={option.value} value={option.value}>
                  {option.icon} {option.label}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {currentPlan.steps.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 border-2 border-dashed border-gray-300 rounded-lg">
          <div className="text-4xl mb-4">🧪</div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">No steps yet</h3>
          <p className="text-gray-600 mb-4">Add your first test step to get started</p>
          {!isReadOnly && (
            <button
              onClick={() => addStep('navigate')}
              className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700"
            >
              🌐 Start with Navigate
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {currentPlan.steps.map((step, index) => (
            <StepForm
              key={index}
              step={step}
              index={index}
              onUpdate={updateStep}
              onDelete={deleteStep}
              onMoveUp={(i) => moveStep(i, i - 1)}
              onMoveDown={(i) => moveStep(i, i + 1)}
              isFirst={index === 0}
              isLast={index === currentPlan.steps.length - 1}
              isReadOnly={isReadOnly}
            />
          ))}
        </div>
      )}
    </div>
  );
};

// Helper function to get default args for each tool type
function createNewStep(tool: MCPTool['tool']): MCPTool {
  switch (tool) {
    case 'navigate':
      return { tool: 'navigate', args: { url: '' } };
    case 'fillByRole':
      return { tool: 'fillByRole', args: { role: '', name: '', value: '' } };
    case 'clickByRole':
      return { tool: 'clickByRole', args: { role: '', name: '' } };
    case 'expectByRole':
      return { tool: 'expectByRole', args: { role: '', name: '' } };
    case 'expectURL':
      return { tool: 'expectURL', args: { url: '' } };
    case 'snapshotARIA':
      return { tool: 'snapshotARIA', args: { label: '' } };
    default:
      return { tool: 'navigate', args: { url: '' } };
  }
}

function getDefaultArgsForTool(tool: MCPTool['tool']): MCPTool['args'] {
  switch (tool) {
    case 'navigate':
      return { url: '' };
    case 'fillByRole':
      return { role: '', name: '', value: '' };
    case 'clickByRole':
    case 'expectByRole':
      return { role: '', name: '' };
    case 'expectURL':
      return { url: '' };
    case 'snapshotARIA':
      return { label: '' };
    default:
      return { url: '' }; // Default to navigate args
  }
}

export default TestBuilder;