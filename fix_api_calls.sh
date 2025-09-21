#!/bin/bash

# Script to fix all api. calls to apiClient. calls in Next.js files

# Fix imports
sed -i '' 's/import { api }/import { apiClient }/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx

# Fix function calls
sed -i '' 's/api\.post/apiClient.post/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx
sed -i '' 's/api\.get/apiClient.get/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx
sed -i '' 's/api\.put/apiClient.put/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx

# Fix response.data references to direct access since apiClient returns data directly
sed -i '' 's/\.data\.id/.id/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx
sed -i '' 's/\.data;/;/g' /Users/krkaushikkumar/Desktop/K/frontend/pages/tests/new.tsx

echo "Fixed API calls in pages/tests/new.tsx"