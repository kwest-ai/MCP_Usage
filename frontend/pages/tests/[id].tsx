import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import { Test, Run, CompiledPlan, MCPTool } from '@/types';
import { apiClient } from '@/lib/api';
import Layout from '@/components/Layout';
import TestBuilder from '@/components/TestBuilder';
import SpurInputPanel from '@/components/SpurInputPanel';
import RunTimeline from '@/components/RunTimeline';
import dynamic from 'next/dynamic';
import StatusBadge from '@/components/StatusBadge';

const VNCViewer = dynamic(() => import('@/components/VNCViewer'), {
  ssr: false,
  loading: () => <div>Loading VNC viewer...</div>
});

export default function TestDetailPage() {
  const router = useRouter();
  const { id, run, vncOnly } = router.query;
  
  const [test, setTest] = useState<Test | null>(null);
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isExecutionMode, setIsExecutionMode] = useState(false);
  const [selectedBottomTab, setSelectedBottomTab] = useState('console');
  const [executingStepIndex, setExecutingStepIndex] = useState<number | null>(null);
  const [autoExecute, setAutoExecute] = useState(true);
  const [isVNCOnlyMode, setIsVNCOnlyMode] = useState(!!vncOnly);

  // Load test data
  useEffect(() => {
    if (!id) return;
    
    const loadTest = async () => {
      try {
        setLoading(true);
        
        // For development/demo purposes, use sample data if API fails
        try {
          const testData = await apiClient.get<Test>(`/tests/${id}`);
          setTest(testData);
          
          // If run ID is provided in query, switch to execution mode
          if (run) {
            setIsExecutionMode(true);
            // Load run data
            try {
              const runData = await apiClient.get<Run>(`/api/v1/runs/${run}`);
              setActiveRun(runData);
            } catch (runErr) {
              console.error('Failed to load run data:', runErr);
            }
          }
        } catch (apiErr) {
          // Use sample data for demo
          const sampleTest: Test = {
            id: id as string,
            project_id: 'default-project',
            name: 'Figma Login Test',
            description: 'Automated test for Figma login flow with form validation and user authentication',
            mode: 'compiled',
            tags: [],
            plan: {
              schema: 'compiled_plan@1',
              steps: [
                {
                  tool: 'navigate',
                  args: { url: 'https://figma.com' }
                },
                {
                  tool: 'clickByRole',
                  args: { role: 'button', name: 'Log in' }
                },
                {
                  tool: 'fillByRole',
                  args: { role: 'textbox', name: 'Email', value: 'test@example.com' }
                },
                {
                  tool: 'fillByRole',
                  args: { role: 'textbox', name: 'Password', value: 'password123' }
                },
                {
                  tool: 'clickByRole',
                  args: { role: 'button', name: 'Sign in' }
                },
                {
                  tool: 'expectURL',
                  args: { url: 'https://figma.com/files' }
                }
              ],
              assertions: [],
              meta: {}
            },
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
          };
          setTest(sampleTest);
          setIsExecutionMode(true); // Switch to execution mode for demo
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load test');
      } finally {
        setLoading(false);
      }
    };
    
    loadTest();
  }, [id, run]);

  // Keyboard shortcuts for VNC-only mode
  useEffect(() => {
    const handleKeyPress = (event: KeyboardEvent) => {
      // Toggle VNC-only mode with F11 or Ctrl+Shift+V
      if (event.key === 'F11' || (event.ctrlKey && event.shiftKey && event.key === 'V')) {
        event.preventDefault();
        if (isExecutionMode && activeRun) {
          setIsVNCOnlyMode(prev => !prev);
        }
      }
      // Exit VNC-only mode with Escape
      if (event.key === 'Escape' && isVNCOnlyMode) {
        event.preventDefault();
        setIsVNCOnlyMode(false);
      }
    };

    document.addEventListener('keydown', handleKeyPress);
    return () => document.removeEventListener('keydown', handleKeyPress);
  }, [isExecutionMode, activeRun, isVNCOnlyMode]);

  // Save test
  const handleSave = async (updatedTestData: Partial<Test>) => {
    if (!test || !id) return;
    
    try {
      setSaving(true);
      const savedTest = await apiClient.put<Test>(`/tests/${id}`, {
        name: updatedTestData.name || test.name,
        plan: updatedTestData.plan || test.plan,
        description: updatedTestData.description || test.description,
      });
      setTest(savedTest);
      return true;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to save test');
      return false;
    } finally {
      setSaving(false);
    }
  };

  // Save and run test
  const handleSaveAndRun = async (updatedTest: Partial<Test>) => {
    if (!test || !id) return;
    
    try {
      setRunning(true);
      
      // First save the test
      const saveSuccess = await handleSave(updatedTest);
      if (!saveSuccess) {
        setRunning(false);
        return;
      }
      
      // Then start execution
      const newRun = await apiClient.post<Run>('/api/v1/runs/', {
        test_id: id,
        environment: 'development',
        browser_matrix: [{ browser: 'chromium', version: 'latest' }],
      });
      
      setActiveRun(newRun);
      setIsExecutionMode(true);
      
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start test execution');
    } finally {
      setRunning(false);
    }
  };

  // Handle plan updates
  const handlePlanUpdate = (newPlan: CompiledPlan) => {
    if (test) {
      setTest({ ...test, plan: newPlan });
    }
  };

  // Handle adding a new step with auto-execution
  const handleAddStep = async (newStep: MCPTool) => {
    if (!test) return;
    
    const updatedPlan = {
      ...test.plan,
      steps: [...test.plan.steps, newStep]
    };
    
    const updatedTest = { ...test, plan: updatedPlan };
    setTest(updatedTest);
    
    // Auto-save the step
    await handleSave(updatedTest);
    
    // Auto-execute if enabled and in execution mode
    if (autoExecute && isExecutionMode) {
      const stepIndex = updatedPlan.steps.length - 1;
      await executeStep(stepIndex);
    }
  };

  // Execute a single step
  const executeStep = async (stepIndex: number) => {
    if (!test || !activeRun) return;
    
    try {
      setExecutingStepIndex(stepIndex);
      
      // Execute single step via API
      await apiClient.post(`/api/v1/runs/${activeRun.id}/steps/${stepIndex}/execute`);
      
    } catch (err: any) {
      console.error('Step execution failed:', err);
    } finally {
      setExecutingStepIndex(null);
    }
  };

  // Handle step editing
  const handleEditStep = (index: number, updatedStep: MCPTool) => {
    if (!test) return;
    
    const updatedSteps = [...test.plan.steps];
    updatedSteps[index] = updatedStep;
    
    const updatedPlan = { ...test.plan, steps: updatedSteps };
    const updatedTest = { ...test, plan: updatedPlan };
    
    setTest(updatedTest);
    handleSave(updatedTest);
  };

  // Handle step deletion
  const handleDeleteStep = (index: number) => {
    if (!test) return;
    
    const updatedSteps = test.plan.steps.filter((_, i) => i !== index);
    const updatedPlan = { ...test.plan, steps: updatedSteps };
    const updatedTest = { ...test, plan: updatedPlan };
    
    setTest(updatedTest);
    handleSave(updatedTest);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading test...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <div className="text-center">
          <div className="text-4xl mb-4">⚠️</div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={() => router.push('/tests')}
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700"
          >
            Back to Tests
          </button>
        </div>
      </div>
    );
  }

  if (!test) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <div className="text-center">
          <div className="text-4xl mb-4">❓</div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Test Not Found</h2>
          <p className="text-gray-600 mb-4">The test you're looking for doesn't exist.</p>
          <button
            onClick={() => router.push('/tests')}
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700"
          >
            Back to Tests
          </button>
        </div>
      </div>
    );
  }

  // VNC-only mode - Show only the VNC viewer without any other UI
  if (isVNCOnlyMode && isExecutionMode && activeRun) {
    return (
      <div className="h-screen w-screen bg-black relative">
        <VNCViewer 
          runId={activeRun.id}
          className="w-full h-full"
        />
        
        {/* Minimal controls overlay */}
        <div className="absolute top-4 left-4 flex space-x-2">
          <button
            onClick={() => setIsVNCOnlyMode(false)}
            className="px-3 py-1 bg-black bg-opacity-70 text-white rounded text-sm hover:bg-opacity-90"
            title="Exit VNC-only mode"
          >
            Exit VNC Mode
          </button>
        </div>
      </div>
    );
  }

  // Spur-style full-screen interface matching the screenshot
  return (
    <div className="h-screen flex flex-col bg-white">
      {/* Top Header - Matching Screenshot */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-gray-200 bg-white shadow-sm">
        <div className="flex items-center space-x-4">
          {/* Close button */}
          <button
            onClick={() => router.push('/tests')}
            className="text-gray-400 hover:text-gray-600 text-lg"
          >
            ✕
          </button>
          
          {/* Test name */}
          <span className="text-base font-medium text-gray-900">{test.name}</span>
          
          {/* Refresh/reload icon */}
          <button className="text-gray-400 hover:text-gray-600">
            🔄
          </button>
          
          {/* URL display */}
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <span>https://figma.com</span>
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
            <button className="w-8 h-4 bg-gray-200 rounded-full relative">
              <div className="w-3 h-3 bg-white rounded-full absolute left-0.5 top-0.5 shadow-sm"></div>
            </button>
          </div>
          
          {/* Action buttons */}
          <button
            onClick={() => setIsExecutionMode(false)}
            className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
          >
            Close Browser
          </button>
          <button
            onClick={() => handleSave(test)}
            disabled={saving}
            className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 disabled:opacity-50"
          >
            Save Test
          </button>
          <button
            onClick={() => handleSaveAndRun(test)}
            disabled={running || saving}
            className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
          >
            {running ? 'Starting...' : 'Save and Run Test'}
          </button>
        </div>
      </div>

      {/* Main Content - Exact Layout from Screenshot */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar - Test Steps Panel */}
        <div className="w-80 border-r border-gray-200 bg-white flex flex-col">
          {/* Tab Headers - Test Steps, Dependencies, Details */}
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
          
          {/* Control Bar - Auto-run dropdown and action buttons */}
          <div className="flex items-center justify-between px-4 py-2 bg-white border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <select className="text-sm border border-gray-300 rounded px-2 py-1 bg-white">
                <option>Auto-run</option>
                <option>Manual</option>
              </select>
            </div>
            <div className="flex space-x-2">
              <button className="text-sm px-3 py-1 text-gray-600 hover:text-gray-800">
                Reset
              </button>
              <button 
                className="text-sm px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
                onClick={() => handleSaveAndRun(test)}
                disabled={running}
              >
                {running ? 'Running Steps...' : 'Rerun Steps...'}
              </button>
            </div>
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
            steps={test.plan.steps}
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
              {/* Browser View */}
              <div className="flex-1 bg-white relative">
                <VNCViewer 
                  runId={activeRun.id}
                  className="w-full h-full"
                />
                
                {/* VNC-only mode button */}
                <div className="absolute top-4 left-4">
                  <button
                    onClick={() => setIsVNCOnlyMode(true)}
                    className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 shadow-lg"
                    title="Enter VNC-only mode (full screen)"
                  >
                    🖥️ VNC Only
                  </button>
                </div>
              </div>
              
              {/* Bottom Tabs - Matching Screenshot Layout */}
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
                      <RunTimeline runId={activeRun.id} />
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
                <div className="text-center py-12">
                  <div className="text-4xl mb-4">🧪</div>
                  <h3 className="text-lg font-medium text-gray-900 mb-2">Test Editor Mode</h3>
                  <p className="text-gray-600 mb-6">
                    Configure your test steps on the left, then click "Save and Run Test" to see the live browser automation.
                  </p>
                  <button
                    onClick={() => handleSaveAndRun(test)}
                    disabled={running || test.plan.steps.length === 0}
                    className="inline-flex items-center px-6 py-3 bg-blue-600 text-white text-base font-medium rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {running && (
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    )}
                    {running ? 'Starting Test...' : 'Save and Run Test'}
                  </button>
                  
                  {test.plan.steps.length === 0 && (
                    <p className="mt-4 text-sm text-gray-500">
                      Add at least one test step to run the test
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