// Core MCP Tool Types
export type MCPTool =
  | { tool: "navigate"; args: { url: string } }
  | { tool: "fillByRole"; args: { role: string; name: string; value: string } }
  | { tool: "clickByRole"; args: { role: string; name: string } }
  | { tool: "expectByRole"; args: { role: string; name: string } }
  | { tool: "expectURL"; args: { url: string } }
  | { tool: "snapshotARIA"; args: { label: string } };

// Compiled Plan Schema
export interface CompiledPlan {
  schema: "compiled_plan@1";
  steps: MCPTool[];
  assertions: any[];
  meta: Record<string, any>;
}

// Test Entity
export interface Test {
  id: string;
  project_id: string; // Add missing project_id
  name: string;
  mode: "manual" | "scenario" | "compiled"; // Match backend enum
  plan: CompiledPlan;
  tags: string[]; // Add tags
  created_at: string;
  updated_at: string;
  description?: string;
}

// Run Status Types
export type RunStatus = "queued" | "running" | "passed" | "failed" | "cancelled";

// Run Entity
export interface Run {
  id: string;
  test_id: string;
  test_name?: string;
  status: RunStatus;
  started_at: string;
  finished_at?: string;
  duration?: number;
  error_message?: string;
  metadata?: Record<string, any>;
  enable_vnc?: boolean;
}

// Audit Event Types
export interface AuditEvent {
  id: string;
  run_id: string;
  event_type: "step_started" | "step_completed" | "step_failed" | "run_started" | "run_completed" | "run_failed";
  step_index?: number;
  timestamp: string;
  data: Record<string, any>;
  message?: string;
}

// Artifact Types
export interface Artifact {
  id: string;
  run_id: string;
  type: "screenshot" | "video" | "trace" | "har" | "log";
  filename: string;
  size: number;
  url: string;
  created_at: string;
  metadata?: Record<string, any>;
}

// VNC Session
export interface VNCSession {
  token: string;
  ws_url: string;
  expires_at: string;
}

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

// Form Types  
export interface CreateTestRequest {
  project_id: string; // Required by backend
  name: string;
  mode: "manual" | "scenario" | "compiled"; // Match backend enum values
  description?: string;
  plan: CompiledPlan; // Required by backend
  tags?: string[]; // Optional tags
}

export interface UpdateTestRequest extends Partial<CreateTestRequest> {
  id: string;
}

export interface CreateRunRequest {
  test_id: string;
  env?: Record<string, any>; // Environment variables
  browser_matrix?: BrowserConf[]; // Browser configuration
  metadata?: Record<string, any>;
}

// Browser Configuration (matching backend schema)
export interface BrowserConf {
  family: "chromium" | "firefox" | "webkit";
  viewport: string; // e.g., "1280x800"
  locale: string; // e.g., "en-US"
}

// Project Types (missing from original)
export interface Project {
  id: string;
  name: string;
  description?: string;
  tenant_id: string;
  created_at: string;
  updated_at: string;
}

export interface CreateProjectRequest {
  name: string;
  description?: string;
}

// Step Editor Types
export interface StepFormData {
  tool: MCPTool['tool'];
  args: MCPTool['args'];
}

// UI State Types
export interface TestBuilderState {
  isDirty: boolean;
  isRunning: boolean;
  currentRunId?: string;
}

export interface RunViewState {
  activeTab: "timeline" | "artifacts" | "console";
  isLive: boolean;
  vncConnected: boolean;
}

// Dashboard Stats
export interface DashboardStats {
  total_tests: number;
  total_runs: number;
  success_rate: number;
  recent_runs: Run[];
}