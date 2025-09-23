# Frontend API Integration Guide

## Backend Endpoints

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
No authentication required for local development.

## API Endpoints

### 1. Tenants
```typescript
// Create tenant
POST /tenants
Content-Type: application/json
Body: "tenant-name-string"  // Raw JSON string, not object
Response: { id: string, name: string }

// Example:
curl -X POST http://localhost:8000/api/v1/tenants \
  -H 'Content-Type: application/json' \
  -d '"my-tenant-name"'
```

### 2. Test Suites
```typescript
// Create suite
POST /suites
Content-Type: application/json
Body: {
  tenant_id: string,
  name: string,
  description?: string
}
Response: { id: string, name: string, description: string }

// Get suite
GET /suites/{suite_id}
Response: {
  id: string,
  tenant_id: string,
  name: string,
  description: string,
  created_at: string
}

// List suites for tenant
GET /tenants/{tenant_id}/suites
Response: Array<{
  id: string,
  name: string,
  description: string,
  created_at: string
}>
```

### 3. Tests
```typescript
// Create test
POST /tests
Content-Type: application/json
Body: {
  suite_id: string,
  name: string,
  type: "web" | "mobile",
  config?: { mcp_url?: string }
}
Response: { id: string, name: string, type: string }

// Get test
GET /tests/{test_id}
Response: {
  id: string,
  suite_id: string,
  name: string,
  type: string,
  config: object,
  created_at: string
}

// List tests in suite
GET /suites/{suite_id}/tests
Response: Array<{
  id: string,
  name: string,
  type: string,
  config: object,
  created_at: string
}>
```

### 4. Live Builder (Core Feature)
```typescript
// Start live session
POST /live/{test_id}/start
Response: { session_id: string }

// Stop live session
POST /live/{test_id}/stop
Response: { ok: boolean }

// Add step (two modes)
POST /live/{test_id}/step
Content-Type: application/json

// Mode 1: Direct action
Body: {
  action: string,           // e.g. "browser_navigate"
  params: object,          // e.g. { url: "https://example.com" }
  auto?: boolean          // default true, false = queue only
}

// Mode 2: Natural language instruction
Body: {
  instruction: string,    // e.g. "Navigate to example.com and take screenshot"
  auto?: boolean         // default true, false = queue only
}

Response: {
  type: "step.event",
  step_id: string,
  step_ordinal: number,
  status: "RUNNING" | "PASSED" | "FAILED" | "QUEUED",
  step: { action: string, params: object },
  result?: object,
  error?: string
}

// Run all steps
POST /live/{test_id}/run-all
Response: { ok: boolean, count: number }

// Reset all steps
POST /live/{test_id}/reset
Response: { ok: boolean }

// SSE Events Stream
GET /live/{test_id}/events
Accept: text/event-stream
Response: Server-Sent Events stream

Event Format:
event: step
data: {
  type: "step.event",
  step_id: string,
  step_ordinal: number,
  status: "RUNNING" | "PASSED" | "FAILED" | "QUEUED",
  step: { action: string, params: object },
  result?: {
    content: Array<{
      type: "text" | "image",
      text?: string,
      data?: string,     // base64 image data
      mimeType?: string  // e.g. "image/png"
    }>
  },
  error?: string
}
```

## Available MCP Tools (Playwright)
Common actions you can use in steps:
- `browser_navigate` - params: `{ url: string }`
- `browser_take_screenshot` - params: `{}`
- `browser_click` - params: `{ selector: string }`
- `browser_type` - params: `{ selector: string, text: string }`
- `browser_wait_for_element` - params: `{ selector: string }`
- More available via `/mcp/status` endpoint

## Frontend Integration Pattern

### 1. Setup SSE Connection
```typescript
const eventSource = new EventSource(`/api/v1/live/${testId}/events`);
eventSource.onmessage = (event) => {
  const stepEvent = JSON.parse(event.data);
  updateStepStatus(stepEvent);
};
```

### 2. Add Steps
```typescript
// Auto-run step
const response = await fetch(`/api/v1/live/${testId}/step`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    action: 'browser_navigate',
    params: { url: 'https://example.com' },
    auto: true
  })
});

// Queue step
const response = await fetch(`/api/v1/live/${testId}/step`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    instruction: 'Take a screenshot of the page',
    auto: false
  })
});
```

### 3. Step Status Management
```typescript
interface StepStatus {
  id: string;
  ordinal: number;
  action: string;
  params: object;
  status: 'QUEUED' | 'RUNNING' | 'PASSED' | 'FAILED';
  result?: any;
  error?: string;
}
```

## Error Handling
- 400: Bad request (validation error)
- 404: Resource not found
- 500: Server error (check logs)
- For tenant creation: ensure unique names or handle duplicate constraint errors