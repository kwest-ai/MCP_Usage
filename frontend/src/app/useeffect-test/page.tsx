'use client';

import React, { useState, useEffect } from 'react';

export default function UseEffectTestPage() {
  console.log('🧪 UseEffectTest COMPONENT RENDERING');
  
  const [count, setCount] = useState(0);
  const [useEffectRan, setUseEffectRan] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  
  const addLog = (message: string) => {
    setLogs(prev => [...prev, `${new Date().toISOString()}: ${message}`]);
  };
  
  console.log('🧪 UseEffectTest about to declare useEffect...');
  
  useEffect(() => {
    console.log('🚀🚀🚀 useEffect TEST RUNNING!');
    addLog('🚀🚀🚀 useEffect TEST RUNNING!');
    setUseEffectRan(true);
    
    const timer = setTimeout(() => {
      console.log('🚀🚀🚀 useEffect TIMER executed');
      addLog('🚀🚀🚀 useEffect TIMER executed');
      setCount(prev => prev + 1);
    }, 1000);
    
    return () => {
      console.log('🚀🚀🚀 useEffect CLEANUP');
      addLog('🚀🚀🚀 useEffect CLEANUP');
      clearTimeout(timer);
    };
  }, []);
  
  console.log('🧪 UseEffectTest current count:', count);
  
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-4">UseEffect Test</h1>
      <div className="space-y-2">
        <p>Count: {count}</p>
        <p>UseEffect Ran: {useEffectRan ? '✅ YES' : '❌ NO'}</p>
        <p>Check console for useEffect logs</p>
        
        <div className="mt-4">
          <h2 className="text-lg font-semibold">State-based Logs:</h2>
          <div className="bg-gray-100 p-2 rounded max-h-40 overflow-y-auto">
            {logs.length === 0 ? (
              <p className="text-gray-500">No logs yet...</p>
            ) : (
              logs.map((log, index) => (
                <div key={index} className="text-xs">{log}</div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}