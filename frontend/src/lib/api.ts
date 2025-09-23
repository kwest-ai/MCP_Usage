// API client for backend communication
const API_BASE = process.env.NODE_ENV === 'production' 
  ? 'https://your-backend-domain.com/api/v1'
  : '/api/v1';

// Direct backend URL for SSE connections (bypasses Next.js proxy)
const BACKEND_BASE = process.env.NODE_ENV === 'production'
  ? 'https://your-backend-domain.com/api/v1'
  : 'http://localhost:8000/api/v1';

export class APIError extends Error {
  constructor(public status: number, message: string, public details?: unknown) {
    super(message);
    this.name = 'APIError';
  }

  isRateLimit(): boolean {
    return this.status === 429 || this.message.includes('429 Too Many Requests');
  }

  isGroqRateLimit(): boolean {
    return this.isRateLimit() && this.message.includes('api.groq.com');
  }
}

async function apiRequest<T>(
  endpoint: string, 
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  
  const config: RequestInit = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  };

  try {
    const response = await fetch(url, config);
    
    if (!response.ok) {
      const errorText = await response.text();
      let errorData;
      try {
        errorData = JSON.parse(errorText);
      } catch {
        errorData = { detail: errorText };
      }
      
      throw new APIError(response.status, errorData.detail || errorText, errorData);
    }

    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/json')) {
      return await response.json();
    }
    
    return null as T;
  } catch (error) {
    if (error instanceof APIError) {
      throw error;
    }
    throw new APIError(0, `Network error: ${error instanceof Error ? error.message : 'Unknown error'}`);
  }
}

export const api = {
  // Tenants
  createTenant: (name: string) =>
    apiRequest<{ id: string; name: string }>('/tenants', {
      method: 'POST',
      body: JSON.stringify(name), // Raw string, not object
    }),

  // Test Suites
  createSuite: (data: { tenant_id: string; name: string; description?: string }) =>
    apiRequest<{ id: string; name: string; description: string }>('/suites', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getSuite: (suiteId: string) =>
    apiRequest<{
      id: string;
      tenant_id: string;
      name: string;
      description: string;
      created_at: string;
    }>(`/suites/${suiteId}`),

  listSuitesForTenant: (tenantId: string) =>
    apiRequest<Array<{
      id: string;
      name: string;
      description: string;
      created_at: string;
    }>>(`/tenants/${tenantId}/suites`),

  // Tests
  createTest: (data: { suite_id: string; name: string; type: 'web' | 'mobile'; config?: object }) =>
    apiRequest<{ id: string; name: string; type: string }>('/tests', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getTest: (testId: string) =>
    apiRequest<{
      id: string;
      suite_id: string;
      name: string;
      type: string;
      config: object;
      created_at: string;
    }>(`/tests/${testId}`),

  listTestsInSuite: (suiteId: string) =>
    apiRequest<Array<{
      id: string;
      name: string;
      type: string;
      config: object;
      created_at: string;
    }>>(`/suites/${suiteId}/tests`),

  // Steps
  getSteps: (testId: string) =>
    apiRequest<Array<{
      id: string;
      test_id: string;
      ordinal: number;
      kind: string;
      spec_yaml: string | null;
      spec_json: {
        action: string;
        params: Record<string, unknown>;
      } | null;
    }>>(`/tests/${testId}/steps`),

  // Save steps to database (not execute)
  saveSteps: (testId: string, steps: Array<{
    ordinal: number;
    kind: string;
    spec_yaml?: string | null;
    spec_json: {
      action: string;
      params: Record<string, unknown>;
    };
  }>) =>
    apiRequest<{
      ok: boolean;
      count: number;
      steps: Array<{ id: string; ordinal: number; kind: string }>;
    }>(`/tests/${testId}/steps`, {
      method: 'POST',
      body: JSON.stringify(steps),
    }),

  // Delete single step
  deleteStep: (stepId: string) =>
    apiRequest<{ ok: boolean }>(`/steps/${stepId}`, {
      method: 'DELETE',
    }),

  // Delete step and all subsequent steps (cascade delete)
  deleteStepAndAfter: (stepId: string) =>
    apiRequest<{
      ok: boolean;
      deleted_count: number;
      deleted_ordinals: number[];
    }>(`/steps/${stepId}/cascade`, {
      method: 'DELETE',
    }),

  // Live Builder
  startLiveSession: (testId: string) =>
    apiRequest<{ session_id: string }>(`/live/${testId}/start`, {
      method: 'POST',
    }),

  stopLiveSession: (testId: string) =>
    apiRequest<{ ok: boolean }>(`/live/${testId}/stop`, {
      method: 'POST',
    }),

  // Live Builder - execute steps immediately  
  addLiveStep: (testId: string, data: {
    instruction?: string;
    action?: string;
    params?: object;
    auto?: boolean;
  }) =>
    apiRequest<{
      type: string;
      step_id: string;
      step_ordinal: number;
      status: string;
      step: { action: string; params: object };
      result?: object;
      error?: string;
    }>(`/live/${testId}/step`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  runAllSteps: (testId: string) =>
    apiRequest<{ ok: boolean; count: number }>(`/live/${testId}/run-all`, {
      method: 'POST',
    }),

  resetSteps: (testId: string) =>
    apiRequest<{ ok: boolean }>(`/live/${testId}/reset`, {
      method: 'POST',
    }),

  // SSE Events
  createEventSource: (testId: string): EventSource => {
    return new EventSource(`${BACKEND_BASE}/live/${testId}/events`);
  },

  // Health check
  healthCheck: () =>
    apiRequest<{ ok: boolean; service: string }>('/health'),
};