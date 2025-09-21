#!/bin/bash

# Fix API endpoints to use /api/v1/ prefix
cd /Users/krkaushikkumar/Desktop/K/frontend

# Update hooks/useTests.ts
sed -i '' 's|/tests/|/api/v1/tests/|g' src/hooks/useTests.ts

# Update hooks/useRuns.ts  
sed -i '' 's|/runs/|/api/v1/runs/|g' src/hooks/useRuns.ts

# Update pages/tests/[id].tsx
sed -i '' 's|/runs/|/api/v1/runs/|g' pages/tests/[id].tsx

# Update pages/tests/new.tsx
sed -i '' 's|/tests/|/api/v1/tests/|g' pages/tests/new.tsx
sed -i '' 's|/runs/|/api/v1/runs/|g' pages/tests/new.tsx

# Update pages/tests/test-detail-new.tsx
sed -i '' 's|/tests/|/api/v1/tests/|g' pages/tests/test-detail-new.tsx
sed -i '' 's|/runs/|/api/v1/runs/|g' pages/tests/test-detail-new.tsx

# Update components/RunArtifacts.tsx
sed -i '' 's|/artifacts/|/api/v1/artifacts/|g' src/components/RunArtifacts.tsx

echo "Fixed API endpoints to use /api/v1/ prefix"