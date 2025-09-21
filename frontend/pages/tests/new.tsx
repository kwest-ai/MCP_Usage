import { useState } from 'react';
import { useRouter } from 'next/router';
import { CompiledPlan, MCPTool, Run } from '@/types';
import { apiClient } from '@/lib/api';
import SpurInputPanel from '@/components/SpurInputPanel';
import dynamic from 'next/dynamic';
import VNCStatus from '@/components/VNCStatus';
import RunTimeline from '@/components/RunTimeline';

const VNCViewer = dynamic(() => import('@/components/VNCViewer'), {
  ssr: false,
  loading: () => <div>Loading VNC viewer...</div>
});

export default function NewTestPage() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const [testName, setTestName] = useState('');
  const [testDescription, setTestDescription] = useState('');
  const [steps, setSteps] = useState<MCPTool[]>([]);
  
  // Spur interface states
  const [isExecutionMode, setIsExecutionMode] = useState(false);
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [selectedBottomTab, setSelectedBottomTab] = useState('console');
  const [executingStepIndex, setExecutingStepIndex] = useState<number | null>(null);
  const [autoExecute, setAutoExecute] = useState(true);

  // Convert steps to plan
  const plan: CompiledPlan = {
    schema: 'compiled_plan@1',
    steps: steps,
    assertions: [],
    meta: {}
  };

  const handleCreateTest = async () => {
    if (!testName.trim()) {
      setError('Test name is required');
      return;
    }

    try {
      setSaving(true);
      setError(null);
      
      const newTest = await apiClient.post<{ id: string }>('/api/v1/tests/', {
        project_id: "01234567-89ab-cdef-0123-456789abcdef", // Default project UUID
        name: testName,
        mode: "compiled", // Default to compiled mode
        plan: plan,
        tags: []
      });
      
      // Redirect to the test detail page
      router.push(`/api/v1/tests/${newTest.id}`);
    } catch (err: any) {
      let errorMessage = 'Failed to create test';
      
      if (err.response?.data?.detail) {
        const detail = err.response.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (Array.isArray(detail)) {
          // Handle FastAPI validation errors
          errorMessage = detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ');
        } else {
          errorMessage = JSON.stringify(detail);
        }
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(errorMessage);
    } finally {
      setSaving(false);
    }
  };

  const handleCreateAndRun = async () => {
    if (!testName.trim()) {
      setError('Test name is required');
      return;
    }

    try {
      setRunning(true);
      setError(null);
      
      // First create the test
      const testResponse = await apiClient.post<{ id: string }>('/api/v1/tests/', {
        project_id: "01234567-89ab-cdef-0123-456789abcdef", // Default project UUID
        name: testName,
        mode: "compiled", // Default to compiled mode
        plan: plan,
        tags: []
      });
      
      const testId = testResponse.id;
      
      // Then create and start a run with VNC enabled
      const runResponse = await apiClient.post<Run>('/api/v1/runs/', {
        test_id: testId,
        browser_matrix: [{
          family: "chromium",
          viewport: "1280x720",
          locale: "en-US"
        }],
        env: {},
        enable_vnc: true // Enable VNC for real browser viewing
      });
      
      const run = runResponse;
      
      // Switch to execution mode with real run
      setActiveRun({
        id: run.id,
        test_id: testId,
        test_name: testName,
        status: 'running',
        started_at: new Date().toISOString(),
        metadata: {
          plan: plan,
          description: testDescription,
          vnc_enabled: true
        }
      });
      setIsExecutionMode(true);
      
    } catch (err: any) {
      let errorMessage = 'Failed to create and run test';
      
      if (err.response?.data?.detail) {
        const detail = err.response.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (Array.isArray(detail)) {
          // Handle FastAPI validation errors
          errorMessage = detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ');
        } else {
          errorMessage = JSON.stringify(detail);
        }
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(errorMessage);
    } finally {
      setRunning(false);
    }
  };

  // Execute a single step
  const executeStep = async (stepIndex: number) => {
    if (!activeRun || stepIndex >= steps.length) return;
    
    try {
      setExecutingStepIndex(stepIndex);
      
      const step = steps[stepIndex];
      const stepDescription = getStepDescription(step);
      
      // Execute single step via real-time API
      const response = await apiClient.post<{ id: string; status: string }>(`/api/v1/runs/${activeRun.id}/steps`, {
        step: stepDescription,
        action: 'execute'
      });
      
      console.log('Step executed:', response);
      
    } catch (err: any) {
      console.error('Step execution failed:', err);
      setError('Step execution failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setExecutingStepIndex(null);
    }
  };

  // Handle adding a new step with auto-execution
  const handleAddStep = async (newStep: MCPTool) => {
    const updatedSteps = [...steps, newStep];
    setSteps(updatedSteps);
    
    // Auto-execute if enabled and in execution mode
    if (autoExecute && isExecutionMode && activeRun) {
      const stepIndex = updatedSteps.length - 1;
      await executeStep(stepIndex);
    } else if (!isExecutionMode && autoExecute) {
      // If not in execution mode but auto-execute is on, start execution mode
      if (!testName.trim()) {
        setError('Test name is required to start execution');
        return;
      }
      
      try {
        setRunning(true);
        setError(null);
        
        // Create test and start execution
        const testResponse = await apiClient.post<{ id: string }>('/api/v1/tests/', {
          name: testName,
          description: testDescription,
          plan: {
            schema: 'compiled_plan@1',
            steps: updatedSteps,
            assertions: [],
            meta: {}
          }
        });
        
        const testId = testResponse.id;
        
        // Then create and start a run with VNC enabled
        const runResponse = await apiClient.post<{ id: string }>('/api/v1/runs/', {
          test_id: testId,
          browser_matrix: [{
            family: "chromium",
            viewport: "1280x720",
            locale: "en-US"
          }],
          env: {},
          enable_vnc: true
        });
        
        const run = runResponse;
        
        // Switch to execution mode
        setActiveRun({
          id: run.id,
          test_id: testId,
          test_name: testName,
          status: 'running',
          started_at: new Date().toISOString(),
          metadata: {
            plan: {
              schema: 'compiled_plan@1',
              steps: updatedSteps,
              assertions: [],
              meta: {}
            },
            description: testDescription,
            vnc_enabled: true
          }
        });
        setIsExecutionMode(true);
        
        // Execute the new step immediately
        await executeStepRealTime(run.id, newStep);
        
      } catch (err: any) {
        let errorMessage = 'Failed to start execution';
        
        if (err.response?.data?.detail) {
          const detail = err.response.detail;
          if (typeof detail === 'string') {
            errorMessage = detail;
          } else if (Array.isArray(detail)) {
            errorMessage = detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ');
          } else {
            errorMessage = JSON.stringify(detail);
          }
        } else if (err.message) {
          errorMessage = err.message;
        }
        
        setError(errorMessage);
      } finally {
        setRunning(false);
      }
    }
  };

  // Execute a step in real-time using the new API endpoint
  const executeStepRealTime = async (runId: string, step: MCPTool) => {
    try {
      const stepDescription = getStepDescription(step);
      
      const response = await apiClient.post<{ id: string; status: string }>(`/api/v1/runs/${runId}/steps`, {
        step: stepDescription,
        action: 'execute'
      });
      
      console.log('Step executed:', response);
      
    } catch (err: any) {
      console.error('Real-time step execution failed:', err);
    }
  };

  // Helper function to get step description
  const getStepDescription = (step: MCPTool): string => {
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

  // Handle step editing
  const handleEditStep = (index: number, updatedStep: MCPTool) => {
    const updatedSteps = [...steps];
    updatedSteps[index] = updatedStep;
    setSteps(updatedSteps);
  };

  // Handle step deletion
  const handleDeleteStep = (index: number) => {
    const updatedSteps = steps.filter((_, i) => i !== index);
    setSteps(updatedSteps);
  };

  return (
    // Spur-style full-screen interface
    <div className="h-screen flex flex-col bg-white">
      {/* Top Header - Spur Style */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-gray-200 bg-white shadow-sm">
        <div className="flex items-center space-x-4">
          {/* Close button */}
          <button
            onClick={() => router.push('/tests')}
            className="text-gray-400 hover:text-gray-600 text-lg"
          >
            ✕
          </button>
          
          {/* Test name input - editable */}
          <input
            type="text"
            value={testName}
            onChange={(e) => setTestName(e.target.value)}
            className="text-base font-medium text-gray-900 bg-transparent border-none focus:outline-none focus:ring-1 focus:ring-blue-500 rounded px-2 py-1"
            placeholder="Enter test name..."
          />
          
          {/* Refresh/reload icon */}
          <button className="text-gray-400 hover:text-gray-600">
            🔄
          </button>
          
          {/* URL display */}
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <span>New Test</span>
          </div>
          
          {/* Connection status */}
          {isExecutionMode && activeRun && (
            <div className="flex items-center space-x-2 px-2 py-1 bg-green-50 rounded-md">
              <div className="w-2 h-2 bg-green-500 rounded-full"></div>
              <span className="text-sm text-green-600 font-medium">Connected</span>
            </div>
          )}
        </div>
        
        {/* Right side actions */}
        <div className="flex items-center space-x-2">
          {/* Guided Mode toggle */}
          <div className="flex items-center space-x-2 text-sm text-gray-500">
            <span>Guided Mode</span>
            <button 
              className={`w-8 h-4 rounded-full relative transition-colors ${autoExecute ? 'bg-blue-600' : 'bg-gray-200'}`}
              onClick={() => setAutoExecute(!autoExecute)}
            >
              <div className={`w-3 h-3 bg-white rounded-full absolute top-0.5 shadow-sm transition-transform ${autoExecute ? 'left-4' : 'left-0.5'}`}></div>
            </button>
          </div>
          
          {/* Action buttons */}
          {isExecutionMode && (
            <button
              onClick={() => setIsExecutionMode(false)}
              className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
            >
              Close Browser
            </button>
          )}
          <button
            onClick={handleCreateTest}
            disabled={saving || !testName.trim()}
            className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 disabled:opacity-50"
          >
            {saving ? 'Saving...' : 'Save Test'}
          </button>
          <button
            onClick={handleCreateAndRun}
            disabled={running || saving || !testName.trim()}
            className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
          >
            {running ? 'Starting...' : 'Save and Run Test'}
          </button>
        </div>
      </div>

      {/* Error display */}
      {error && (
        <div className="px-4 py-2 bg-red-50 border-b border-red-200">
          <p className="text-sm text-red-700">
            {typeof error === 'string' ? error : JSON.stringify(error)}
          </p>
        </div>
      )}

      {/* Main Content - Spur Layout */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar - Test Steps Panel */}
        <div className="w-80 border-r border-gray-200 bg-white flex flex-col">
          {/* Tab Headers */}
          <div className="flex border-b border-gray-200 bg-white">
            <button className="px-4 py-3 text-sm font-medium text-blue-600 border-b-2 border-blue-600 bg-white">
              Test Steps
            </button>
            <button className="px-4 py-3 text-sm font-medium text-gray-500 hover:text-gray-700 bg-gray-50">
              Dependencies
            </button>
            <button className="px-4 py-3 text-sm font-medium text-gray-500 hover:text-gray-700 bg-gray-50">
              Details
            </button>
          </div>
          
          {/* Control Bar */}
          <div className="flex items-center justify-between px-4 py-2 bg-white border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <select 
                className="text-sm border border-gray-300 rounded px-2 py-1 bg-white"
                value={autoExecute ? 'auto-run' : 'manual'}
                onChange={(e) => setAutoExecute(e.target.value === 'auto-run')}
              >
                <option value="auto-run">Auto-run</option>
                <option value="manual">Manual</option>
              </select>
            </div>
            <div className="flex space-x-2">
              <button 
                className="text-sm px-3 py-1 text-gray-600 hover:text-gray-800"
                onClick={() => setSteps([])}
              >
                Reset
              </button>
              <button 
                className="text-sm px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
                onClick={handleCreateAndRun}
                disabled={running || steps.length === 0}
              >
                {running ? 'Running Steps...' : 'Run All Steps...'}
              </button>
            </div>
          </div>

          {/* Description section */}
          <div className="px-4 py-3 border-b border-gray-200">
            <textarea
              value={testDescription}
              onChange={(e) => setTestDescription(e.target.value)}
              placeholder="Describe what this test does..."
              className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-blue-500 resize-none"
              rows={2}
            />
          </div>

          {/* Spursor waiting message */}
          <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              <div className="w-4 h-4 rounded-full bg-blue-100 flex items-center justify-center">
                <span className="text-xs">🎯</span>
              </div>
              <span>Spursor is waiting for your instruction</span>
            </div>
          </div>
          
          {/* Test Steps Content */}
          <SpurInputPanel
            steps={steps}
            onAddStep={handleAddStep}
            onEditStep={handleEditStep}
            onDeleteStep={handleDeleteStep}
            onExecuteStep={executeStep}
            executingStep={executingStepIndex}
            runId={activeRun?.id}
            isReadOnly={false}
            className="flex-1"
          />
        </div>

        {/* Right Main Area */}
        <div className="flex-1 flex flex-col">
          {isExecutionMode && activeRun ? (
            <>
              {/* Browser View with Real VNC */}
              <div className="flex-1 bg-white relative">
                {/* VNC Status */}
                <div className="absolute top-4 right-4 z-10 bg-white rounded-lg shadow-lg p-3 border max-w-sm">
                  <div className="space-y-1">
                    <div className="flex items-center space-x-1">
                      <span className="w-2 h-2 bg-green-500 rounded-full"></span>
                      <span className="text-sm font-medium text-gray-700">Real Browser VNC</span>
                    </div>
                    <div className="text-xs text-gray-500">
                      Live browser automation streaming
                    </div>
                  </div>
                </div>
                
                {/* VNC Viewer */}
                <VNCViewer 
                  runId={activeRun.id}
                  className="w-full h-full"
                />
              </div>
              
              {/* Bottom Tabs */}
              <div className="h-48 border-t border-gray-200 bg-white flex flex-col">
                {/* Tab Headers */}
                <div className="flex border-b border-gray-200 bg-gray-50">
                  {['Agents', 'Console', 'Network', 'Extracted Variables', 'Configs'].map((tab) => (
                    <button
                      key={tab}
                      onClick={() => setSelectedBottomTab(tab.toLowerCase().replace(' ', ''))}
                      className={`px-4 py-2 text-sm font-medium ${
                        selectedBottomTab === tab.toLowerCase().replace(' ', '')
                          ? 'text-blue-600 border-b-2 border-blue-600 bg-white'
                          : 'text-gray-500 hover:text-gray-700 bg-gray-50'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>
                
                {/* Tab Content */}
                <div className="flex-1 p-4 overflow-auto">
                  {selectedBottomTab === 'agents' && (
                    <div className="text-gray-600 text-sm">
                      <p>Agent execution details will appear here...</p>
                    </div>
                  )}
                  {selectedBottomTab === 'console' && (
                    <div className="space-y-2">
                      {activeRun && <RunTimeline runId={activeRun.id} />}
                    </div>
                  )}
                  {selectedBottomTab === 'network' && (
                    <div className="text-gray-600 text-sm">
                      <p>Network requests will appear here...</p>
                    </div>
                  )}
                  {selectedBottomTab === 'extractedvariables' && (
                    <div className="text-gray-600 text-sm">
                      <p>Extracted variables will appear here...</p>
                    </div>
                  )}
                  {selectedBottomTab === 'configs' && (
                    <div className="text-gray-600 text-sm">
                      <p>Configuration settings will appear here...</p>
                    </div>
                  )}
                </div>
              </div>
            </>
          ) : (
            /* Editor Mode */
            <div className="flex-1 p-6 bg-gray-50 overflow-auto">
              <div className="max-w-4xl mx-auto">
                {/* VNC Status Component */}
                <VNCStatus />
                
                <div className="text-center py-12">
                  <div className="text-4xl mb-4">🧪</div>
                  <h3 className="text-lg font-medium text-gray-900 mb-2">Test Builder Mode</h3>
                  <p className="text-gray-600 mb-6">
                    Create your test steps on the left using natural language, then click "Save and Run Test" to see the live browser automation.
                  </p>
                  <button
                    onClick={handleCreateAndRun}
                    disabled={running || steps.length === 0 || !testName.trim()}
                    className="inline-flex items-center px-6 py-3 bg-blue-600 text-white text-base font-medium rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {running && (
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    )}
                    {running ? 'Starting Test...' : 'Save and Run Test'}
                  </button>
                  
                  {steps.length === 0 && (
                    <p className="mt-4 text-sm text-gray-500">
                      Add test steps on the left to get started
                    </p>
                  )}
                  
                  {!testName.trim() && (
                    <p className="mt-2 text-sm text-gray-500">
                      Enter a test name to continue
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}