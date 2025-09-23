'use client';

import { TestBuilder } from '@/components/TestBuilder';

interface PageProps {
  searchParams: { testId?: string };
}

export default function TestBuilderPage({ searchParams }: PageProps) {
  const testId = searchParams.testId;
  console.log('🎯 PAGE - testId from searchParams:', testId);

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <TestBuilder testId={testId} />
      </div>
    </div>
  );
}