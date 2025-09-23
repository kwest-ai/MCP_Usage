'use client';

import dynamic from 'next/dynamic';
import { useState, useEffect } from 'react';

// Force client-side only rendering
const ClientOnlyComponent = dynamic(() => Promise.resolve(() => {
  const [status, setStatus] = useState('Client Loading...');
  const [counter, setCounter] = useState(0);

  useEffect(() => {
    setStatus('✅ CLIENT HYDRATION WORKING!');
    const interval = setInterval(() => {
      setCounter(prev => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={{ padding: '20px', border: '2px solid green', margin: '20px' }}>
      <h2>Client-Only Component Test</h2>
      <div><strong>Status:</strong> {status}</div>
      <div><strong>Counter:</strong> {counter}</div>
    </div>
  );
}), {
  ssr: false,
  loading: () => <div>Loading client component...</div>
});

export default function ForceClientTest() {
  return (
    <div style={{ padding: '20px' }}>
      <h1>Force Client-Side Test</h1>
      <ClientOnlyComponent />
    </div>
  );
}