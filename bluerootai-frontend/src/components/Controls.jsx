import React, { useEffect, useState } from 'react';
import { getControlState, setPump, setValve } from '../api/client';

export default function Controls() {
  const [pump, setPumpState] = useState(false);
  const [valve, setValveState] = useState(false);
  const [loading, setLoading] = useState(false);
  const [lastAction, setLastAction] = useState(null);
  const [isConnected, setIsConnected] = useState(true);
  const [pumpInfo, setPumpInfo] = useState(null);

  useEffect(() => {
    let cancelled = false;
    
    async function fetchState() {
      try {
        const s = await getControlState();
        if (!cancelled) {
          setPumpState(Boolean(s.pump));
          setValveState(Boolean(s.valve));
          setPumpInfo(s.pump_info || null);
          setIsConnected(true);
        }
      } catch (error) {
        console.error('Error fetching control state:', error);
        if (!cancelled) {
          setIsConnected(false);
        }
      }
    }
    
    fetchState();
    return () => { cancelled = true; };
  }, []);

  async function togglePump() {
    setLoading(true);
    setLastAction(null);
    
    try {
      const res = await setPump(!pump);
      setPumpState(Boolean(res.pump));
      setLastAction({
        type: 'pump',
        action: res.pump ? 'turned ON' : 'turned OFF',
        timestamp: new Date()
      });
    } catch (error) {
      console.error('Error toggling pump:', error);
      
      // Check if it's a cooldown error (429 status)
      if (error.response?.status === 429) {
        const errorData = error.response.data;
        setLastAction({
          type: 'pump',
          action: `in cooldown - ${errorData.error}`,
          timestamp: new Date(),
          error: false, // Not a real error, just cooldown
          cooldown: true
        });
      } else {
        setLastAction({
          type: 'pump',
          action: 'failed',
          timestamp: new Date(),
          error: true
        });
      }
    }
    setLoading(false);
  }

  async function toggleValve() {
    setLoading(true);
    setLastAction(null);
    
    try {
      const res = await setValve(!valve);
      setValveState(Boolean(res.valve));
      setLastAction({
        type: 'valve',
        action: res.valve ? 'opened' : 'closed',
        timestamp: new Date()
      });
    } catch (error) {
      console.error('Error toggling valve:', error);
      setLastAction({
        type: 'valve',
        action: 'failed',
        timestamp: new Date(),
        error: true
      });
    }
    setLoading(false);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-800">System Controls</h2>
        <div className="flex items-center gap-2">
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
          <span className="text-sm text-gray-600">
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </div>
      
      <div className="grid gap-4 md:grid-cols-2">
        {/* Pump Control */}
        <div className="rounded-lg border border-gray-200 p-6 shadow-sm bg-white">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="text-3xl">💧</div>
              <div>
                <h3 className="font-semibold text-gray-800">Water Pump</h3>
                <p className="text-sm text-gray-600">Controls water circulation</p>
              </div>
            </div>
            <div className={`px-3 py-1 rounded-full text-sm font-medium ${
              pump ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
            }`}>
              {pump ? 'ON' : 'OFF'}
            </div>
            {pumpInfo && pumpInfo.cooldown_remaining_seconds && (
              <div className="text-xs text-yellow-600 mt-1">
                ⏳ Cooldown: {Math.ceil(pumpInfo.cooldown_remaining_seconds)}s remaining
              </div>
            )}
          </div>
          
          <button 
            onClick={togglePump} 
            disabled={loading || !isConnected}
            className={`w-full py-3 px-4 rounded-lg font-medium transition-all duration-200 ${
              pump 
                ? 'bg-red-600 hover:bg-red-700 text-white' 
                : 'bg-green-600 hover:bg-green-700 text-white'
            } ${
              loading || !isConnected 
                ? 'opacity-50 cursor-not-allowed' 
                : 'hover:shadow-md'
            }`}
          >
            {loading ? (
              <div className="flex items-center justify-center gap-2">
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Processing...</span>
              </div>
            ) : (
              `${pump ? 'Turn OFF' : 'Turn ON'} Pump`
            )}
          </button>
        </div>

        {/* Valve Control */}
        <div className="rounded-lg border border-gray-200 p-6 shadow-sm bg-white">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="text-3xl">🚰</div>
              <div>
                <h3 className="font-semibold text-gray-800">Water Valve</h3>
                <p className="text-sm text-gray-600">Controls water flow</p>
              </div>
            </div>
            <div className={`px-3 py-1 rounded-full text-sm font-medium ${
              valve ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'
            }`}>
              {valve ? 'OPEN' : 'CLOSED'}
            </div>
          </div>
          
          <button 
            onClick={toggleValve} 
            disabled={loading || !isConnected}
            className={`w-full py-3 px-4 rounded-lg font-medium transition-all duration-200 ${
              valve 
                ? 'bg-red-600 hover:bg-red-700 text-white' 
                : 'bg-blue-600 hover:bg-blue-700 text-white'
            } ${
              loading || !isConnected 
                ? 'opacity-50 cursor-not-allowed' 
                : 'hover:shadow-md'
            }`}
          >
            {loading ? (
              <div className="flex items-center justify-center gap-2">
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Processing...</span>
              </div>
            ) : (
              `${valve ? 'Close' : 'Open'} Valve`
            )}
          </button>
        </div>
      </div>
      
      {/* Last Action Feedback */}
      {lastAction && (
        <div className={`rounded-lg p-4 border ${
          lastAction.error 
            ? 'bg-red-50 border-red-200' 
            : lastAction.cooldown
            ? 'bg-yellow-50 border-yellow-200'
            : 'bg-green-50 border-green-200'
        }`}>
          <div className="flex items-center gap-2">
            <span className={`text-lg ${
              lastAction.error ? 'text-red-500' : 
              lastAction.cooldown ? 'text-yellow-500' : 'text-green-500'
            }`}>
              {lastAction.error ? '❌' : 
               lastAction.cooldown ? '⏳' : '✅'}
            </span>
            <span className={`font-medium ${
              lastAction.error ? 'text-red-700' : 
              lastAction.cooldown ? 'text-yellow-700' : 'text-green-700'
            }`}>
              {lastAction.type === 'pump' ? 'Pump' : 'Valve'} {lastAction.action}
            </span>
            <span className="text-sm text-gray-500">
              at {lastAction.timestamp.toLocaleTimeString()}
            </span>
          </div>
          {lastAction.cooldown && (
            <div className="mt-2 text-sm text-yellow-600">
              💡 This is normal - the pump has a 5-minute cooldown for safety
            </div>
          )}
        </div>
      )}
      
      {!isConnected && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <div className="flex items-center gap-2">
            <span className="text-yellow-500">⚠️</span>
            <span className="text-yellow-700 font-medium">Connection Lost</span>
            <span className="text-yellow-600">Controls are disabled until connection is restored.</span>
          </div>
        </div>
      )}
    </div>
  );
}