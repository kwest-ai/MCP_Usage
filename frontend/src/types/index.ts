// API types for backend integration
export interface Tenant {
  id: string;
  name: string;
}

export interface TestSuite {
  id: string;
  tenant_id: string;
  name: string;
  description?: string;
  created_at: string;
}

export interface Test {
  id: string;
  suite_id: string;
  name: string;
  type: 'web' | 'mobile';
  config: {
    mcp_url?: string;
  };
  created_at: string;
}

export interface StepSpec {
  action: string;
  params: Record<string, unknown>;
}

export interface Step {
  id: string;
  test_id: string;
  ordinal: number;
  kind: string;
  spec_json: StepSpec;
}

export type StepStatus = 'QUEUED' | 'RUNNING' | 'PASSED' | 'FAILED';

export interface StepResult {
  content?: Array<{
    type: 'text' | 'image';
    text?: string;
    data?: string; // base64 for images
    mimeType?: string;
  }>;
}

export interface StepEvent {
  type: 'step.event';
  step_id: string;
  step_ordinal: number;
  status: StepStatus;
  step: StepSpec;
  result?: StepResult;
  error?: string;
}

export interface LiveSession {
  session_id: string;
}

// UI state types
export interface UIStep {
  id: string;
  ordinal: number;
  action: string;
  params: Record<string, unknown>;
  status: StepStatus;
  result?: StepResult;
  error?: string;
  isEditing?: boolean;
}

export interface TestRunState {
  isRunning: boolean;
  currentStep?: number;
  totalSteps: number;
}

// Form types
export interface StepFormData {
  instruction?: string;
  action?: string;
  params?: Record<string, unknown>;
  auto?: boolean;
}

export interface CreateTestRequest {
  suite_id: string;
  name: string;
  type: 'web' | 'mobile';
  config?: {
    mcp_url?: string;
  };
}

export interface AddStepRequest {
  instruction?: string;
  action?: string;
  params?: Record<string, unknown>;
  auto?: boolean;
}