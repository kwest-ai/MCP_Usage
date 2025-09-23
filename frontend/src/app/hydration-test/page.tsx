'use client';

import { useState, useEffect } from 'react';

export default function HydrationTest() {
  const [counter, setCounter] = useState(0);
  const [status, setStatus] = useState('Initial State');

  useEffect(() => {
    setStatus('useEffect Executed!');
    const interval = setInterval(() => {
      setCounter(prev => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-4">React Hydration Test</h1>
      <div className="space-y-4">
        <div>
          <strong>Status:</strong> {status}
        </div>
        <div>
          <strong>Counter:</strong> {counter}
        </div>
        <button 
          onClick={() => setCounter(prev => prev + 10)}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
        >
          Add 10
        </button>
      </div>
    </div>
  );
}