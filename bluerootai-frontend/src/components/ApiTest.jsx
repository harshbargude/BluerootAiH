import React, { useEffect, useState } from 'react';
import { getSensors } from '../api/client';

export default function ApiTest() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function testApi() {
      try {
        console.log('[ApiTest] Testing API call...');
        const result = await getSensors();
        console.log('[ApiTest] API result:', result);
        setData(result);
        setError(null);
      } catch (err) {
        console.error('[ApiTest] API error:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    
    testApi();
    const interval = setInterval(testApi, 5000);
    return () => clearInterval(interval);
  }, []);

  if (loading) return <div>Loading API test...</div>;
  if (error) return <div style={{color: 'red'}}>Error: {error}</div>;

  return (
    <div style={{padding: '20px', border: '1px solid #ccc', margin: '10px'}}>
      <h3>API Test Results</h3>
      <pre>{JSON.stringify(data, null, 2)}</pre>
      <p>Last updated: {new Date().toLocaleTimeString()}</p>
    </div>
  );
}
