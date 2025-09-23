'use client';

import { TestBuilder } from '@/components/TestBuilder';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

interface TestPageProps {
  searchParams: { testId?: string };
}

// Generate a simple UUID-like string for default testId
function generateTestId(): string {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0;
    const v = c === 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
}

export default function TestPage({ searchParams }: TestPageProps) {
  const router = useRouter();
  const paramTestId = searchParams.testId;
  
  // If no testId provided, create a default one and update the URL
  useEffect(() => {
    if (!paramTestId) {
      const defaultTestId = generateTestId();
      console.log('🎯 No testId provided, creating default:', defaultTestId);
      router.replace(`/test?testId=${defaultTestId}`);
    }
  }, [paramTestId, router]);
  
  // Use parameter testId or fallback to known working testId
  const effectiveTestId = paramTestId || '837de362-1c86-4383-850d-b4b88baaba41';
  
  console.log('🎯 TEST PAGE - testId from searchParams:', paramTestId, 'effective:', effectiveTestId);

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <TestBuilder testId={effectiveTestId} />
      </div>
    </div>
  );
}