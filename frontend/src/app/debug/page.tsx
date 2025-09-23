'use client';

import { useState, useEffect } from 'react';

export default function DebugPage() {
  const [counter, setCounter] = useState(0);
  const [effectRan, setEffectRan] = useState(false);

  useEffect(() => {
    console.log('🚀 DEBUG: useEffect is running!');
    setEffectRan(true);
  }, []);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-4">Debug Page</h1>
      <div className="space-y-4">
        <div>
          <p>Counter: {counter}</p>
          <button 
            onClick={() => setCounter(c => c + 1)}
            className="px-4 py-2 bg-blue-500 text-white rounded"
          >
            Increment
          </button>
        </div>
        <div>
          <p>useEffect ran: {effectRan ? '✅ YES' : '❌ NO'}</p>
        </div>
      </div>
    </div>
  );
}