# Test Automation Frontend

A comprehensive Next.js frontend for managing and executing automated tests with real-time monitoring capabilities.

## 🚀 Features

- **Test Builder**: Visual step-by-step test creation with drag-and-drop interface
- **Live Monitoring**: Real-time test execution with VNC viewer and timeline
- **Artifact Management**: Screenshot galleries, video recordings, and trace files
- **Dashboard**: Overview of test statistics and recent activity
- **Responsive Design**: Mobile-friendly interface built with TailwindCSS

## 🛠️ Tech Stack

- **Framework**: Next.js 14 with TypeScript
- **Styling**: TailwindCSS + shadcn/ui components
- **State Management**: TanStack React Query
- **HTTP Client**: Axios with interceptors
- **Real-time**: Server-Sent Events (SSE)
- **VNC Viewer**: noVNC integration
- **Authentication**: JWT with localStorage

## 📦 Installation

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Set up environment variables**:
   ```bash
   cp .env.local.example .env.local
   ```
   
   Update `.env.local` with your backend URL:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8080
   NEXT_PUBLIC_VNC_WS_URL=ws://localhost:8080/vnc-proxy
   ```

3. **Start development server**:
   ```bash
   npm run dev
   ```

4. **Open in browser**:
   ```
   http://localhost:3000
   ```

## 🏗️ Project Structure

```
frontend/
├── src/
│   ├── pages/                 # Next.js pages
│   │   ├── index.tsx         # Dashboard
│   │   ├── tests/            # Test management
│   │   ├── runs/             # Run monitoring
│   │   └── reports/          # Report viewing
│   │
│   ├── components/           # React components
│   │   ├── Layout.tsx        # App shell
│   │   ├── TestBuilder.tsx   # Step editor
│   │   ├── RunTimeline.tsx   # Real-time timeline
│   │   ├── LiveVNCViewer.tsx # VNC integration
│   │   ├── RunArtifacts.tsx  # Artifact gallery
│   │   └── StatusBadge.tsx   # Status indicators
│   │
│   ├── hooks/                # Custom React hooks
│   │   ├── useTests.ts       # Test CRUD operations
│   │   ├── useRuns.ts        # Run monitoring + SSE
│   │   ├── useArtifacts.ts   # Artifact management
│   │   └── useAuth.ts        # Authentication
│   │
│   ├── lib/                  # Core utilities
│   │   ├── api.ts           # Axios configuration
│   │   ├── sse.ts           # Server-Sent Events
│   │   └── vnc.ts           # noVNC wrapper
│   │
│   ├── types/               # TypeScript definitions
│   │   └── index.ts         # API types & schemas
│   │
│   └── utils/               # Helper functions
│       ├── formatters.ts    # Date/time formatting
│       └── validators.ts    # Form validation
│
├── public/                  # Static assets
├── package.json
├── tailwind.config.js
└── tsconfig.json
```

## 🧪 Test Step Types

The frontend supports the following MCP tools for test automation:

### Navigation
- **Navigate**: `{ tool: "navigate", args: { url: string } }`

### Interactions
- **Fill Field**: `{ tool: "fillByRole", args: { role: string, name: string, value: string } }`
- **Click Element**: `{ tool: "clickByRole", args: { role: string, name: string } }`

### Assertions
- **Expect Element**: `{ tool: "expectByRole", args: { role: string, name: string } }`
- **Expect URL**: `{ tool: "expectURL", args: { url: string } }`

### Documentation
- **Take Screenshot**: `{ tool: "snapshotARIA", args: { label: string } }`

## 📡 API Integration

### Backend Endpoints

- `GET /tests` - List all tests
- `GET /tests/{id}` - Get test details
- `PUT /tests/{id}` - Update test
- `POST /runs` - Start test execution
- `GET /runs/{id}/stream` - SSE stream for real-time updates
- `GET /runs/{id}/vnc-token` - Get VNC session token
- `GET /runs/{id}/artifacts` - List run artifacts

### Real-time Updates

The frontend uses Server-Sent Events for live monitoring:

```typescript
// Example SSE connection for run monitoring
const connection = createRunSSE(runId, {
  onStepUpdate: (stepIndex, status, data) => {
    // Update timeline UI
  },
  onRunComplete: (status, data) => {
    // Handle completion
  }
});
```

## 🎨 UI Components

### TestBuilder
- Visual step editor with form validation
- Drag-and-drop reordering
- Real-time preview
- Support for all MCP tool types

### RunTimeline
- Live step progression
- Error handling and retries
- Event details expansion
- Connection status indicator

### LiveVNCViewer
- Embedded noVNC client
- Automatic token management
- Connection health monitoring
- Responsive scaling

### RunArtifacts
- Screenshot gallery with modal preview
- Video playback
- Downloadable trace/HAR files
- Bulk download functionality

## 🔐 Authentication

Simple JWT-based authentication:

```typescript
// Login flow
const { login } = useAuth();
const result = await login(email, password);

// Protected routes
const { isAuthenticated } = useAuthGuard();
```

## 🚀 Deployment

### Development
```bash
npm run dev
```

### Production Build
```bash
npm run build
npm start
```

### Docker (Optional)
```bash
docker build -t test-frontend .
docker run -p 3000:3000 test-frontend
```

## 🔧 Configuration

### Environment Variables
- `NEXT_PUBLIC_API_URL` - Backend API base URL
- `NEXT_PUBLIC_VNC_WS_URL` - VNC WebSocket proxy URL

### TailwindCSS
Fully configured with custom design system and dark mode support.

### React Query
Optimized caching with smart refetch strategies for real-time data.

## 🐛 Development Notes

### Type Safety
All API responses and component props are fully typed with TypeScript.

### Error Handling
Comprehensive error boundaries and user-friendly error messages.

### Performance
- Optimistic updates for better UX
- Smart polling and SSE connections
- Lazy loading for large artifact lists

### Accessibility
- ARIA labels and roles
- Keyboard navigation support
- Screen reader compatibility

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.