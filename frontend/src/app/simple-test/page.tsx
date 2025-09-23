'use client';

import { useState, useEffect } from 'react';

export default function SimpleTest() {
  const [message, setMessage] = useState('Server Rendered');
  const [clickCount, setClickCount] = useState(0);

  useEffect(() => {
    console.log('🎯 SimpleTest useEffect running!');
    setMessage('Client Hydrated Successfully!');
    
    // Add a visual indicator that changes every second
    const interval = setInterval(() => {
      setMessage(prev => prev + ' ⚡');
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const handleClick = () => {
    setClickCount(prev => prev + 1);
    console.log('Button clicked, count:', clickCount + 1);
  };

  return (
    <div style={{ padding: '20px', fontFamily: 'Arial, sans-serif' }}>
      <h1>Simple React Test</h1>
      <div style={{ margin: '20px 0' }}>
        <strong>Status:</strong> {message}
      </div>
      <div style={{ margin: '20px 0' }}>
        <strong>Click Count:</strong> {clickCount}
      </div>
      <button 
        onClick={handleClick}
        style={{ 
          padding: '10px 20px', 
          fontSize: '16px', 
          backgroundColor: '#007bff', 
          color: 'white', 
          border: 'none', 
          borderRadius: '4px',
          cursor: 'pointer'
        }}
      >
        Click Me!
      </button>
      <div style={{ marginTop: '20px', fontSize: '12px', color: '#666' }}>
        If you see &quot;Client Hydrated Successfully!&quot; and the button works, React is functioning.
      </div>
    </div>
  );
}