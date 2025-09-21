import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import { Test, CompiledPlan, Run } from '@/types';
import { apiClient } from '@/lib/api';
import TestBuilder from '@/components/TestBuilder';
import RunTimeline from '@/components/RunTimeline';
import StatusBadge from '@/components/StatusBadge';

export default function TestDetailPage() {
  const router = useRouter();
  const { id, run } = router.query;
  
  const [test, setTest] = useState<Test | null>(null);
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isExecutionMode, setIsExecutionMode] = useState(false);
  const [selectedBottomTab, setSelectedBottomTab] = useState('console');

  // Load test data
  useEffect(() => {
    if (!id) return;
    
    const loadTest = async () => {
      try {
        setLoading(true);
        const response = await apiClient.get<Test>(`/api/v1/tests/${id}`);
        setTest(response);
        
        // If run ID is provided in query, switch to execution mode
        if (run) {
          setIsExecutionMode(true);
          // Load run data
          try {
            const runResponse = await apiClient.get<Run>(`/api/v1/runs/${run}`);
            setActiveRun(runResponse);
          } catch (runErr) {
            console.error('Failed to load run data:', runErr);
          }
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load test');
      } finally {
        setLoading(false);
      }
    };
    
    loadTest();
  }, [id, run]);

  // Save test
  const handleSave = async (updatedTest: Partial<Test>) => {
    if (!test || !id) return;
    
    try {
      setSaving(true);
      const response = await apiClient.put<Test>(`/api/v1/tests/${id}`, {
        name: updatedTest.name || test.name,
        plan: updatedTest.plan || test.plan,
        description: updatedTest.description || test.description,
      });
      setTest(response);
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
      const runResponse = await apiClient.post<Run>('/api/v1/runs/', {
        test_id: id,
        environment: 'development',
        browser_matrix: [{ browser: 'chromium', version: 'latest' }],
      });
      
      const newRun = runResponse;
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

  // Spursor-like full-screen interface
  return (
    <div className="h-screen flex flex-col bg-white">
      {/* Top Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 bg-white">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => router.push('/tests')}
            className="text-gray-500 hover:text-gray-700"
          >
            ✕
          </button>
          <div className="flex items-center space-x-2">
            <span className="text-lg font-medium">{test.name}</span>
            {isExecutionMode && activeRun && (
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                <span className="text-sm text-green-600">Connected</span>
              </div>
            )}
          </div>
        </div>
        
        <div className="flex items-center space-x-3">
          <span className="text-sm text-gray-500">figma.com</span>
          
          {!isExecutionMode ? (
            <div className="flex items-center space-x-2">
              <button
                onClick={() => handleSave(test)}
                disabled={saving}
                className="px-4 py-2 text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 disabled:opacity-50"
              >
                Save Test
              </button>
              <button
                onClick={() => handleSaveAndRun(test)}
                disabled={running || saving}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
              >
                {running ? 'Starting...' : 'Save and Run Test'}
              </button>
            </div>
          ) : (
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setIsExecutionMode(false)}
                className="px-4 py-2 text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
              >
                Close Browser
              </button>
              <button
                onClick={() => handleSaveAndRun(test)}
                disabled={running}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
              >
                {running ? 'Restarting...' : 'Save and Run Test'}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex">
        {/* Left Sidebar - Test Steps */}
        <div className="w-96 border-r border-gray-200 bg-gray-50 flex flex-col">
          {/* Tab Headers */}
          <div className="flex border-b border-gray-200 bg-white">
            <button className="px-4 py-2 text-sm font-medium text-blue-600 border-b-2 border-blue-600">
              Test Steps
            </button>
            <button className="px-4 py-2 text-sm font-medium text-gray-500 hover:text-gray-700">
              Dependencies
            </button>
            <button className="px-4 py-2 text-sm font-medium text-gray-500 hover:text-gray-700">
              Details
            </button>
          </div>
          
          {/* Control Bar */}
          <div className="flex items-center justify-between px-4 py-2 bg-white border-b border-gray-200">
            <select className="text-sm border rounded px-2 py-1">
              <option>Auto-run</option>
              <option>Manual</option>
            </select>
            <div className="flex space-x-2">
              <button className="text-sm px-3 py-1 bg-gray-100 rounded hover:bg-gray-200">
                Reset
              </button>
              <button 
                className="text-sm px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
                onClick={() => handleSaveAndRun(test)}
                disabled={running}
              >
                {running ? 'Running...' : 'Rerun Steps...'}
              </button>
            </div>
          </div>
          
          {/* Test Steps Content */}
          <div className="flex-1 overflow-auto p-4">
            <TestBuilder
              test={test}
              onPlanUpdate={handlePlanUpdate}
              isReadOnly={isExecutionMode}
              className="space-y-3"
            />
          </div>
        </div>

        {/* Right Main Area */}
        <div className="flex-1 flex flex-col">
          {isExecutionMode && activeRun ? (
            <>
              {/* Browser View */}
              <div className="flex-1 bg-white relative">
                <div className="absolute inset-0">
                  {/* VNC Viewer Placeholder - Replace with actual VNC component when available */}
                  <div className="w-full h-full bg-gray-100 flex items-center justify-center">
                    <div className="text-center">
                      <div className="text-4xl mb-4">🌐</div>
                      <h3 className="text-lg font-medium text-gray-900 mb-2">Browser Automation View</h3>
                      <p className="text-gray-600">Live browser session will appear here</p>
                      <div className="mt-4 text-sm text-gray-500">
                        Run ID: {activeRun.id}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              
              {/* Bottom Tabs */}
              <div className="h-64 border-t border-gray-200 bg-white flex flex-col">
                {/* Tab Headers */}
                <div className="flex border-b border-gray-200">
                  {['Console', 'Network', 'Extracted Variables', 'Configs'].map((tab) => (
                    <button
                      key={tab}
                      onClick={() => setSelectedBottomTab(tab.toLowerCase().replace(' ', ''))}
                      className={`px-4 py-2 text-sm font-medium ${
                        selectedBottomTab === tab.toLowerCase().replace(' ', '')
                          ? 'text-blue-600 border-b-2 border-blue-600'
                          : 'text-gray-500 hover:text-gray-700'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>
                
                {/* Tab Content */}
                <div className="flex-1 overflow-auto p-4">
                  {selectedBottomTab === 'console' && (
                    <div>
                      <RunTimeline runId={activeRun.id} />
                    </div>
                  )}
                  {selectedBottomTab === 'network' && (
                    <div className="text-gray-500">Network requests will appear here</div>
                  )}
                  {selectedBottomTab === 'extractedvariables' && (
                    <div className="text-gray-500">Extracted variables will appear here</div>
                  )}
                  {selectedBottomTab === 'configs' && (
                    <div className="text-gray-500">Configuration details will appear here</div>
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