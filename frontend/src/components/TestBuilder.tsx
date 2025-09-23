'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { StepList } from '@/components/StepList';
import { ControlPanel } from '@/components/ControlPanel';
import { BrowserView } from '@/components/BrowserView';
import { api, APIError } from '@/lib/api';
import { InstructionParser } from '@/lib/instructionParser';
import { LiveSession, UIStep, StepStatus } from '@/types';
import { Loader2 } from 'lucide-react';

interface TestBuilderProps {
  testId?: string;
}

export const TestBuilder: React.FC<TestBuilderProps> = ({ testId }) => {
  console.log('🎯 TestBuilder COMPONENT RENDERING - testId:', testId);
  
  // SIMPLE EFFECT TEST - no dependencies
  useEffect(() => {
    console.log('🚀 SIMPLE useEffect running on mount');
    setUseEffectExecuted(true);
    setLoadingStatus('Simple useEffect executed');
    setDebugInfo('Simple useEffect executed');
  }, []);
  
  // SECONDARY EFFECT - testId dependent
  useEffect(() => {
    console.log('🚀 TESTID useEffect running with testId:', testId);
    if (!testId) {
      setDebugInfo('❌ No testId provided');
      setLoadingStatus('No testId provided');
      return;
    }
    
    setDebugInfo(`testId useEffect executed with: ${testId}`);
    setLoadingStatus(`Loading steps for testId: ${testId}`);
    
    // Load steps from API
    const loadSteps = async () => {
      try {
        console.log('📥 Loading steps for test:', testId);
        
        const backendSteps = await api.getSteps(testId);
        console.log('📊 Backend steps loaded:', backendSteps);
        setLoadingStatus(`Loaded ${backendSteps.length} steps from backend`);
        
        const uiSteps: UIStep[] = backendSteps.map(step => {
          let action = 'unknown';
          let params = {};
          
          if (step.spec_json) {
            action = step.spec_json.action || step.kind || 'unknown';
            params = step.spec_json.params || {};
          } else if (step.spec_yaml) {
            try {
              const yamlMatch = step.spec_yaml.match(/action:\s*(\w+)/);
              if (yamlMatch) {
                action = yamlMatch[1];
              }
              const targetMatch = step.spec_yaml.match(/target:\s*["']([^"']+)["']/);
              if (targetMatch) {
                params = { target: targetMatch[1] };
              }
            } catch (parseError) {
              console.warn('Failed to parse spec_yaml for step:', step.id, parseError);
            }
          } else {
            action = step.kind || 'unknown';
          }
          
          return {
            id: step.id,
            // Use 1-based ordinals to match backend SSE step_ordinal values
            ordinal: step.ordinal,
            action,
            params,
            status: 'QUEUED' as StepStatus
          };
        });
        
        console.log('🎯 UI steps prepared:', uiSteps);
        setSteps(uiSteps);
        setDebugInfo(`✅ Loaded ${uiSteps.length} steps successfully`);
        setLoadingStatus(`✅ Loaded ${uiSteps.length} steps successfully`);
        
      } catch (error) {
        console.error('❌ Failed to load steps:', error);
        setDebugInfo(`❌ Error loading steps: ${error instanceof Error ? error.message : String(error)}`);
        setLoadingStatus(`❌ Error: ${error instanceof Error ? error.message : String(error)}`);
      }
    };
    
    loadSteps();
  }, [testId]);
  
  const [session, setSession] = useState<LiveSession | null>(null);
  const [steps, setSteps] = useState<UIStep[]>([]);
  const [debugInfo, setDebugInfo] = useState<string>(`TestBuilder rendered with testId: ${testId}`);
  const [useEffectExecuted, setUseEffectExecuted] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState<string>('Not started');
  
  console.log('🎯 TestBuilder current steps state:', steps, 'length:', steps.length);
  const [isRunning, setIsRunning] = useState(false);
  const [autoRun, setAutoRun] = useState(false);
  const [currentStepIndex, setCurrentStepIndex] = useState<number | null>(null);
  const [isRateLimited, setIsRateLimited] = useState(false);

  console.log('🎯 TestBuilder all hooks declared, about to declare useEffect...');

  // EMERGENCY BYPASS: Manual step loading function (no useEffect dependency)
  const manualLoadSteps = async () => {
    console.log('🔧 MANUAL LOAD STEPS - testId:', testId);
    setUseEffectExecuted(false); // Mark as manual instead
    setLoadingStatus('Manual load triggered');
    setDebugInfo(`Manual load triggered with testId: ${testId}`);
    
    if (!testId) {
      console.log('❌ No testId provided, skipping step loading');
      setDebugInfo('❌ No testId provided');
      setLoadingStatus('No testId provided');
      return;
    }
    
    try {
      console.log('📥 Manual Loading steps for test:', testId);
      setLoadingStatus(`Manually loading steps for testId: ${testId}`);
      
      const backendSteps = await api.getSteps(testId);
      console.log('📊 Backend steps loaded manually:', backendSteps);
      setLoadingStatus(`Manually loaded ${backendSteps.length} steps from backend`);
      
      const uiSteps: UIStep[] = backendSteps.map(step => {
        let action = 'unknown';
        let params = {};
        
        if (step.spec_json) {
          action = step.spec_json.action || step.kind || 'unknown';
          params = step.spec_json.params || {};
        } else if (step.spec_yaml) {
          try {
            const yamlMatch = step.spec_yaml.match(/action:\s*(\w+)/);
            if (yamlMatch) {
              action = yamlMatch[1];
            }
            const targetMatch = step.spec_yaml.match(/target:\s*["']([^"']+)["']/);
            if (targetMatch) {
              params = { target: targetMatch[1] };
            }
          } catch (parseError) {
            console.warn('Failed to parse spec_yaml for step:', step.id, parseError);
          }
        } else {
          action = step.kind || 'unknown';
        }
        
        return {
          id: step.id,
          ordinal: step.ordinal,
          action,
          params,
          status: 'QUEUED' as StepStatus
        };
      });
      
      console.log('🎯 UI steps prepared manually:', uiSteps);
      setSteps(uiSteps);
      setDebugInfo(`✅ Manually loaded ${uiSteps.length} steps successfully`);
      setLoadingStatus(`✅ Manually loaded ${uiSteps.length} steps successfully`);
      
    } catch (error) {
      console.error('❌ Failed to manually load steps:', error);
      setDebugInfo(`❌ Manual error: ${error instanceof Error ? error.message : String(error)}`);
      setLoadingStatus(`❌ Manual error: ${error instanceof Error ? error.message : String(error)}`);
    }
  };

  const handleSSEMessage = useCallback((data: { type: string; step_ordinal?: number; status?: string; result?: unknown; error?: string }) => {
    console.log('🔔 SSE Message received:', data); // Debug logging
    switch (data.type) {
      case 'step.event':
        if (data.step_ordinal === undefined) {
          console.log('❌ SSE message missing step_ordinal');
          return;
        }
        console.log(`🚀 Processing step event: step ${data.step_ordinal} -> ${data.status}`);
        const stepIndex = data.step_ordinal - 1; // Convert 1-based to 0-based
        
        if (data.status === 'RUNNING') {
          console.log(`⚡ Step ${data.step_ordinal} RUNNING`);
          setCurrentStepIndex(stepIndex);
          setIsRunning(true);
          updateStepStatus(data.step_ordinal, data.status);
        } else if (data.status === 'PASSED') {
          console.log(`✅ Step ${data.step_ordinal} PASSED`);
          updateStepStatus(data.step_ordinal, data.status);
        } else if (data.status === 'FAILED') {
          console.log(`❌ Step ${data.step_ordinal} FAILED`);
          updateStepStatus(data.step_ordinal, data.status);
          setIsRunning(false);
          setCurrentStepIndex(null);
        }
        break;
      default:
        console.log('Unknown event type:', data.type);
    }
  }, [steps.length]);

  const updateStepStatus = (stepOrdinal: number, status: StepStatus) => {
    console.log(`🔄 Updating step ordinal ${stepOrdinal} to status ${status}`);
    setSteps(prev => {
      console.log('📋 Current steps before update:', prev.map(s => `${s.ordinal}:${s.status}`).join(', '));
      const updated = prev.map((step) => 
        step.ordinal === stepOrdinal ? { ...step, status } : step
      );
      console.log('📋 Updated steps after update:', updated.map(s => `${s.ordinal}:${s.status}`).join(', '));
      
      // Check if all steps are completed
      const completedSteps = updated.filter(s => s.status === 'PASSED' || s.status === 'FAILED');
      console.log(`📊 Completion status: ${completedSteps.length}/${updated.length} completed`);
      
      if (completedSteps.length === updated.length && updated.length > 0) {
        console.log('🎉 All steps completed, stopping execution');
        setIsRunning(false);
        setCurrentStepIndex(null);
      }
      
      return updated;
    });
  };

  // Initialize SSE connection
  useEffect(() => {
    let eventSource: EventSource | null = null;
    // Keep references to handlers for cleanup
    let stepEventHandler: ((event: MessageEvent) => void) | null = null;
    let defaultMessageHandler: ((event: MessageEvent) => void) | null = null;
    
    if (session?.session_id && testId) {
      console.log(`🔌 Establishing SSE connection for test: ${testId}, session: ${session.session_id}`);
      const sseUrl = `http://localhost:8000/api/v1/live/${testId}/events`;
      console.log('📡 SSE URL (direct backend):', sseUrl);
      
      // Create EventSource directly with comprehensive logging
      console.log('🚀 Creating EventSource...');
      eventSource = new EventSource(sseUrl);
      console.log('📍 EventSource created, ReadyState:', eventSource.readyState);
      // Note: EventSource.url is not standardized in all browsers
      const esAny: any = eventSource as any;
      if (esAny && typeof esAny.url === 'string') {
        console.log('🌐 EventSource URL:', esAny.url);
      }
      
      eventSource.onopen = (event) => {
        console.log('✅ SSE connection opened successfully');
        console.log('🔗 SSE ReadyState after open:', eventSource?.readyState);
        console.log('📤 SSE Open Event:', event);
      };
      
      // Default message event (in case server uses implicit event name)
      defaultMessageHandler = (event: MessageEvent) => {
        console.log('📨 [default] Raw SSE message received:', event.data);
        try {
          const data = JSON.parse(event.data);
          console.log('� [default] Parsed SSE data:', data);
          handleSSEMessage(data);
        } catch (error) {
          console.error('❌ [default] Failed to parse SSE message:', error, 'Raw data:', event.data);
        }
      };
      eventSource.onmessage = defaultMessageHandler;

      // Named event: 'step' (backend sends `event: step`)
      stepEventHandler = (event: MessageEvent) => {
        console.log('📨 [step] Raw SSE event received:', event.data);
        try {
          const data = JSON.parse(event.data);
          console.log('📦 [step] Parsed SSE data:', data);
          handleSSEMessage(data);
        } catch (error) {
          console.error('❌ [step] Failed to parse SSE message:', error, 'Raw data:', event.data);
        }
      };
      eventSource.addEventListener('step', stepEventHandler as EventListener);

      eventSource.onerror = (error) => {
        console.error('🚨 SSE connection error:', error);
        console.log('📊 SSE ReadyState after error:', eventSource?.readyState);
        const esAny2: any = eventSource as any;
        if (esAny2 && typeof esAny2.url === 'string') {
          console.log('🔗 SSE URL was:', esAny2.url);
        }
        console.log('📄 SSE Error Event:', error);
        
        // Log connection states
        if (eventSource?.readyState === EventSource.CONNECTING) {
          console.log('🔄 SSE State: CONNECTING (0)');
        } else if (eventSource?.readyState === EventSource.OPEN) {
          console.log('✅ SSE State: OPEN (1)');
        } else if (eventSource?.readyState === EventSource.CLOSED) {
          console.log('❌ SSE State: CLOSED (2)');
        }
      };
    } else {
      console.log('⏸️ SSE connection not established:', { 
        hasSession: !!session?.session_id, 
        hasTestId: !!testId,
        sessionId: session?.session_id 
      });
    }

    return () => {
      if (eventSource) {
        if (stepEventHandler) {
          eventSource.removeEventListener('step', stepEventHandler as EventListener);
        }
        if (defaultMessageHandler) {
          eventSource.onmessage = null;
        }
        eventSource.close();
      }
    };
  }, [session?.session_id, testId, handleSSEMessage]);

  const handleStartSession = async () => {
    console.log('🎬 handleStartSession called!');
    try {
      if (!testId) {
        console.log('❌ No testId available');
        return;
      }
      
      console.log('Starting session for test:', testId);
      const newSession = await api.startLiveSession(testId);
      console.log('Session started:', newSession);
      setSession(newSession);
      setIsRunning(false);
      
    } catch (error) {
      console.error('Failed to start session:', error);
    }
  };

  const handleStopSession = async () => {
    try {
      if (testId) {
        await api.stopLiveSession(testId);
        setSession(null);
        setIsRunning(false);
        setCurrentStepIndex(null);
        
        // Reset step statuses
        setSteps(prev => prev.map(step => ({ ...step, status: 'QUEUED' as StepStatus })));
      }
    } catch (error) {
      console.error('Failed to stop session:', error);
    }
  };

  const handleRunAll = async () => {
    try {
      if (!testId) {
        console.error('❌ No testId available for Run All Steps');
        return;
      }
      
      if (!session?.session_id) {
        console.error('❌ No active session for Run All Steps');
        return;
      }
      
      console.log('🚀 Starting Run All Steps for test:', testId);
      console.log('📊 Current steps before run:', steps.map(s => `${s.ordinal}:${s.status}`).join(', '));
      console.log('🔗 Session active:', session.session_id);
      
      // Reset all step statuses to QUEUED before execution
      setSteps(prev => prev.map(step => ({ ...step, status: 'QUEUED' as StepStatus })));
      console.log('🔄 Reset all steps to QUEUED status');
      
      setIsRunning(true);
      console.log('⏰ Calling API in 1 second to ensure SSE connection is ready...');
      
      // Small delay to ensure SSE connection is established
      setTimeout(async () => {
        try {
          await api.runAllSteps(testId);
          console.log('✅ Run all steps API call completed');
        } catch (error) {
          console.error('🚨 Failed to run all steps:', error);
          setIsRunning(false);
        }
      }, 1000);
      
    } catch (error) {
      console.error('🚨 Failed to run all steps:', error);
      setIsRunning(false);
    }
  };

  const handleReset = async () => {
    try {
      if (testId) {
        await api.resetSteps(testId);
        setCurrentStepIndex(null);
        setIsRunning(false);
        
        // Reset all step statuses
        setSteps(prev => prev.map(step => ({ ...step, status: 'QUEUED' as StepStatus })));
      }
    } catch (error) {
      console.error('Failed to reset session:', error);
    }
  };

  // Helper function to convert backend steps to UI format
  const convertBackendStepsToUI = (backendSteps: Array<{
    id: string;
    test_id: string;
    ordinal: number;
    kind: string;
    spec_yaml: string | null;
    spec_json: { action: string; params: Record<string, unknown> } | null;
  }>): UIStep[] => {
    return backendSteps.map(step => {
      // Handle case where spec_json is null by providing fallbacks
      let action = 'unknown';
      let params = {};
      
      if (step.spec_json) {
        action = step.spec_json.action || step.kind || 'unknown';
        params = step.spec_json.params || {};
      } else if (step.spec_yaml) {
        // Try to extract action from YAML if JSON is not available
        try {
          const yamlMatch = step.spec_yaml.match(/action:\s*(\w+)/);
          if (yamlMatch) {
            action = yamlMatch[1];
          }
          // Try to extract target as a param
          const targetMatch = step.spec_yaml.match(/target:\s*["']([^"']+)["']/);
          if (targetMatch) {
            params = { target: targetMatch[1] };
          }
        } catch (parseError) {
          console.warn('Failed to parse spec_yaml for step:', step.id, parseError);
        }
      } else {
        // Fallback to kind if no spec data is available
        action = step.kind || 'unknown';
      }
      
      return {
        id: step.id,
        ordinal: step.ordinal,
        action,
        params,
        status: 'QUEUED' as StepStatus
      };
    });
  };

  // Helper function to create backend step format - use frontend parser for non-live saves
  const createBackendStep = (stepData: {
    instruction?: string;
    action?: string;
    params?: Record<string, unknown>;
  }, ordinal: number) => {
    // If explicit action/params provided, use them
    if (stepData.action && stepData.params) {
      return {
        ordinal,
        kind: 'user',
        spec_json: { action: stepData.action, params: stepData.params }
      };
    }
    
    // For non-live saves, use frontend parser (since regular save endpoint doesn't have agent)
    if (stepData.instruction) {
      const parsed = InstructionParser.parseInstruction(stepData.instruction);
      console.log('🧠 Frontend parsing for non-live save:', stepData.instruction, '→', parsed);
      
      return {
        ordinal,
        kind: 'user',
        spec_json: { action: parsed.action, params: parsed.params }
      };
    }
    
    // Fallback
    return {
      ordinal,
      kind: 'user',
      spec_json: { 
        action: 'browser_navigate', 
        params: { url: 'https://www.google.com' }
      }
    };
  };

  const handleAddStep = async (stepData: {
    instruction?: string;
    action?: string;
    params?: Record<string, unknown>;
    auto?: boolean;
  }) => {
    console.log('🔧 Adding new step:', stepData);
    console.log('🔧 Current session state:', !!session?.session_id);
    console.log('🔧 Current autoRun state:', autoRun);
    console.log('🔧 Current isRunning state:', isRunning);
    
    // Always save step to backend first (if we have a testId)
    if (testId) {
      try {
        // If auto-run is enabled and session is active, use live API (which saves and executes)
        if (autoRun && session?.session_id && !isRunning) {
          console.log('🚀 Using live API with intelligent backend agent');
          setIsRunning(true);
          
          try {
            // Send instruction directly to live API - backend agent will handle intelligent parsing
            const liveResult = await api.addLiveStep(testId, stepData);
            console.log('✅ Step processed by intelligent agent and executed:', liveResult);
            
            // Clear any previous rate limit state
            setIsRateLimited(false);
            
            // Refresh steps from backend to get the saved step data
            const updatedSteps = await api.getSteps(testId);
            setSteps(convertBackendStepsToUI(updatedSteps));
          } catch (liveError: unknown) {
            console.error('❌ Live step execution failed:', liveError);
            
            // Check if it's a Groq rate limiting error
            if (liveError instanceof APIError && liveError.isGroqRateLimit()) {
              console.warn('⚠️ Groq API rate limit reached. Falling back to frontend parsing...');
              setIsRateLimited(true);
              
              // Clear rate limit status after 60 seconds
              setTimeout(() => setIsRateLimited(false), 60000);
              
              // Fallback to frontend parsing and save without execution
              const backendStep = createBackendStep(stepData, steps.length + 1);
              await api.saveSteps(testId, [backendStep]);
              console.log('✅ Step saved with frontend parsing (rate limit fallback)');
              
              // Refresh steps from backend
              const updatedSteps = await api.getSteps(testId);
              setSteps(convertBackendStepsToUI(updatedSteps));
              
              // Show user-friendly message for Groq API rate limit
              const message = `⚠️ AI service temporarily busy (Groq API rate limit)

Your step "${stepData.instruction || stepData.action || 'action'}" has been saved but not auto-executed.

You can:
• Wait a minute for AI service to recover
• Run the step manually when ready  
• Continue adding steps (they'll be saved)

The AI service will resume automatically soon.`;
              
              alert(message);
            } else if (liveError instanceof Error && liveError.message.includes('429 Too Many Requests')) {
              console.warn('⚠️ Rate limit reached. Falling back to frontend parsing...');
              setIsRateLimited(true);
              
              // Clear rate limit status after 60 seconds
              setTimeout(() => setIsRateLimited(false), 60000);
              
              // Fallback to frontend parsing and save without execution
              const backendStep = createBackendStep(stepData, steps.length + 1);
              await api.saveSteps(testId, [backendStep]);
              console.log('✅ Step saved with frontend parsing (rate limit fallback)');
              
              // Refresh steps from backend
              const updatedSteps = await api.getSteps(testId);
              setSteps(convertBackendStepsToUI(updatedSteps));
              
              // Show user-friendly message for general rate limit
              const message = `⚠️ Service temporarily busy (rate limit reached)

Your step "${stepData.instruction || stepData.action || 'action'}" has been saved but not auto-executed.

You can:
• Wait a minute for service to recover
• Run the step manually when ready
• Continue adding steps (they'll be saved)

Normal operation will resume automatically.`;
              
              alert(message);
            } else {
              // Re-throw other errors
              throw liveError;
            }
          } finally {
            setIsRunning(false);
          }
        } else {
          // Auto-run disabled or no session - just save the step without executing
          console.log('� Saving step to backend only (no execution)');
          
          // Convert to backend format and save (backend uses 1-based ordinals)
          const backendStep = createBackendStep(stepData, steps.length + 1);
          await api.saveSteps(testId, [backendStep]);
          console.log('✅ Step saved to backend');
          
          // Refresh steps from backend to get the real step data with proper IDs
          const updatedSteps = await api.getSteps(testId);
          setSteps(convertBackendStepsToUI(updatedSteps));
          
          console.log('⏸️ Step saved but not executed:', {
            autoRun,
            hasSession: !!session?.session_id,
            isRunning,
            reason: !autoRun ? 'auto-run disabled' : !session?.session_id ? 'no session' : 'system running'
          });
        }
        
      } catch (error) {
        console.error('❌ Failed to save step to backend:', error);
      }
    } else {
      // Fallback: If no testId, create local step (should rarely happen)
      console.log('⚠️ No testId available, creating local step only');
      const newStep: UIStep = {
        id: `temp-${Date.now()}`,
        // Keep UI ordinals 1-based to match backend and SSE events
        ordinal: steps.length + 1,
        action: stepData.action || 'browser_navigate',
        params: stepData.params || (stepData.instruction ? { url: stepData.instruction } : {}),
        status: 'QUEUED'
      };
      setSteps(prev => [...prev, newStep]);
    }
  };

  const handleEditStep = (stepId: string, stepData: { action?: string; params?: Record<string, unknown> }) => {
    setSteps(prev => prev.map(step => 
      step.id === stepId 
        ? { 
            ...step, 
            action: stepData.action || step.action,
            params: stepData.params || step.params,
            status: 'QUEUED' as StepStatus 
          } 
        : step
    ));
  };

  const handleDeleteStep = async (stepId: string) => {
    try {
      // Use cascade delete to remove this step and all subsequent steps
      const result = await api.deleteStepAndAfter(stepId);
      
      // Update UI by filtering out all deleted steps
      setSteps(prev => {
        // Find the step being deleted to get its ordinal
        const deletedStep = prev.find(step => step.id === stepId);
        if (!deletedStep) return prev;
        
        // Remove this step and all steps with higher ordinals
        return prev.filter(step => step.ordinal < deletedStep.ordinal);
      });
      
      console.log(`🗑️ Successfully deleted step ${stepId} and ${result.deleted_count - 1} subsequent steps`);
      console.log(`📊 Deleted ordinals: ${result.deleted_ordinals.join(', ')}`);
    } catch (error) {
      console.error('Failed to delete step:', error);
      // TODO: Show error toast to user
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Debug Panel */}
      <div className="bg-yellow-100 border-b border-yellow-200 px-6 py-2">
        <div className="text-sm font-mono">
          <div>🐛 Debug Info: testId={testId}</div>
          <div>📊 Steps count: {steps.length}</div>
          <div>🎯 Debug: {debugInfo}</div>
          <div>🔄 Session: {session ? 'Connected' : 'None'}</div>
          <div>🚀 UseEffect Executed: {useEffectExecuted ? '✅ YES' : '❌ NO'}</div>
          <div>📋 Loading Status: {loadingStatus}</div>
        </div>
      </div>
      
      {/* Enhanced Header with Status */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Test Builder</h1>
            <p className="text-gray-600 mt-1">Build and run automated tests in real-time</p>
          </div>
          
          <div className="flex items-center gap-6">
            {/* Execution Status */}
            <div className="flex items-center gap-3">
              <div className="text-sm">
                <span className="text-gray-500">Status:</span>
                <span className={`ml-2 px-3 py-1 rounded-full text-sm font-medium ${
                  !session 
                    ? 'bg-gray-100 text-gray-600' 
                    : isRunning 
                      ? 'bg-blue-100 text-blue-800' 
                      : 'bg-green-100 text-green-800'
                }`}>
                  {!session ? 'Disconnected' : isRunning ? 'Running' : 'Ready'}
                </span>
              </div>
              
              {/* Rate Limit Warning */}
              {isRateLimited && (
                <div className="text-sm">
                  <span className={`px-3 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800 border border-yellow-200`}>
                    ⚠️ AI Busy - Manual Mode
                  </span>
                </div>
              )}
              
              {/* Current Step Indicator */}
              {isRunning && currentStepIndex !== null && (
                <div className="text-sm">
                  <span className="text-gray-500">Step:</span>
                  <span className="ml-2 font-mono text-blue-600">
                    {currentStepIndex + 1} / {steps.length}
                  </span>
                </div>
              )}
            </div>

            {/* Session Info */}
            {session && (
              <div className="flex items-center gap-3">
                <div className="text-sm">
                  <span className="text-gray-500">Session:</span>
                  <span className="ml-2 font-mono text-gray-900">{session.session_id.slice(0, 8)}</span>
                </div>
                <div className={`w-2 h-2 rounded-full ${isRunning ? 'bg-blue-500 animate-pulse' : 'bg-green-500'}`}></div>
              </div>
            )}
          </div>
        </div>

      </div>

      {/* Enhanced Floating Execution Status Banner */}
      {isRunning && (
        <div className="fixed top-20 right-6 z-50 bg-gradient-to-r from-blue-600 to-indigo-700 text-white px-6 py-4 rounded-xl shadow-2xl border border-blue-500 ring-4 ring-blue-200 ring-opacity-50">
          <div className="flex items-center gap-4">
            <div className="flex items-center justify-center w-10 h-10 bg-white bg-opacity-20 rounded-full">
              <Loader2 className="w-6 h-6 animate-spin text-white" />
            </div>
            <div className="flex-1">
              <div className="font-semibold text-lg">Executing Test Steps</div>
              <div className="text-blue-100 text-sm flex items-center gap-2">
                <span>Step {(currentStepIndex ?? 0) + 1} of {steps.length}</span>
                <span>•</span>
                <span>{steps.filter(s => s.status === 'PASSED' || s.status === 'FAILED').length} completed</span>
              </div>
              {currentStepIndex !== null && steps[currentStepIndex] && (
                <div className="text-blue-200 text-xs mt-1 font-mono max-w-xs truncate">
                  {steps[currentStepIndex].action}: {JSON.stringify(steps[currentStepIndex].params).slice(0, 50)}...
                </div>
              )}
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold">
                {Math.round((steps.filter(s => s.status === 'PASSED' || s.status === 'FAILED').length / steps.length) * 100)}%
              </div>
              <div className="text-blue-200 text-xs">Complete</div>
            </div>
          </div>
          <div className="mt-3 w-full bg-blue-800 bg-opacity-50 rounded-full h-2">
            <div 
              className="bg-white h-2 rounded-full transition-all duration-500"
              style={{ 
                width: `${(steps.filter(s => s.status === 'PASSED' || s.status === 'FAILED').length / steps.length) * 100}%` 
              }}
            />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex h-[calc(100vh-88px)]">
        {/* Left Panel - Test Steps */}
        <div className="w-1/2 bg-white border-r border-gray-200 flex flex-col">
          {/* Control Panel */}
          <div className="border-b border-gray-200 p-4">
            <ControlPanel
              isRunning={isRunning}
              isSessionActive={!!session}
              onRunAll={handleRunAll}
              onReset={handleReset}
              onStop={handleStopSession}
              stepCount={steps.length}
              completedSteps={steps.filter(s => s.status === 'PASSED' || s.status === 'FAILED').length}
            />
            
            {/* Start Session Button */}
            {!session && testId && (
              <div className="mt-4">
                <button
                  onClick={handleStartSession}
                  className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
                >
                  Start Test Session
                </button>
                <button
                  onClick={() => {
                    console.log('🔄 Manual Load Steps clicked');
                    manualLoadSteps();
                  }}
                  className="px-4 py-2 text-sm font-medium text-blue-600 bg-blue-50 border border-blue-200 rounded-md hover:bg-blue-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  Load Steps
                </button>

              </div>
            )}
          </div>
          
          {/* Steps List */}
          <div className="flex-1 overflow-hidden">
            <StepList
              steps={steps}
              onAddStep={handleAddStep}
              onEditStep={handleEditStep}
              onDeleteStep={handleDeleteStep}
              isAutoRun={autoRun}
              onToggleAutoRun={setAutoRun}
              isSessionRunning={isRunning}
              session={session}
            />
          </div>
        </div>

        {/* Right Panel - Browser View */}
        <div className="w-1/2 bg-gray-100">
          <BrowserView
            isConnected={!!session}
            browserType="web"
          />
        </div>
      </div>
    </div>
  );
};