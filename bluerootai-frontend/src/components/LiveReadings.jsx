import React, { useEffect, useState } from 'react';
import { getSensors } from '../api/client';

const SENSOR_CONFIG = {
  ph: {
    label: 'pH Level',
    unit: 'pH',
    icon: '🧪',
    color: 'blue',
    goodRange: [6.5, 8.5],
    warningRange: [6.0, 9.0]
  },
  tds: {
    label: 'TDS',
    unit: 'ppm',
    icon: '💧',
    color: 'green',
    goodRange: [0, 500],
    warningRange: [0, 1000]
  },
  turb: {
    label: 'Turbidity',
    unit: 'NTU',
    icon: '🌊',
    color: 'orange',
    goodRange: [0, 1],
    warningRange: [0, 5]
  },
  temp: {
    label: 'Temperature',
    unit: '°C',
    icon: '🌡️',
    color: 'red',
    goodRange: [18, 25],
    warningRange: [15, 30]
  }
};

function getStatusColor(value, goodRange, warningRange) {
  if (value === null || value === undefined) return 'gray';
  if (value >= goodRange[0] && value <= goodRange[1]) return 'green';
  if (value >= warningRange[0] && value <= warningRange[1]) return 'yellow';
  return 'red';
}

function SensorCard({ sensorKey, value, config }) {
  const statusColor = getStatusColor(value, config.goodRange, config.warningRange);
  
  return (
    <div className={`rounded-lg border-2 p-4 shadow-sm transition-all duration-300 ${
      statusColor === 'green' ? 'border-green-200 bg-green-50' :
      statusColor === 'yellow' ? 'border-yellow-200 bg-yellow-50' :
      statusColor === 'red' ? 'border-red-200 bg-red-50' :
      'border-gray-200 bg-gray-50'
    }`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <span className="text-2xl">{config.icon}</span>
          <span className="font-semibold text-gray-700">{config.label}</span>
        </div>
        <div className={`w-3 h-3 rounded-full ${
          statusColor === 'green' ? 'bg-green-500' :
          statusColor === 'yellow' ? 'bg-yellow-500' :
          statusColor === 'red' ? 'bg-red-500' :
          'bg-gray-400'
        }`}></div>
      </div>
      
      <div className="text-center">
        <div className={`text-3xl font-bold ${
          statusColor === 'green' ? 'text-green-700' :
          statusColor === 'yellow' ? 'text-yellow-700' :
          statusColor === 'red' ? 'text-red-700' :
          'text-gray-500'
        }`}>
          {value !== null && value !== undefined ? 
            `${value.toFixed(2)} ${config.unit}` : 
            'N/A'
          }
        </div>
        
        {value !== null && value !== undefined && (
          <div className="text-sm text-gray-600 mt-1">
            Range: {config.goodRange[0]}-{config.goodRange[1]} {config.unit}
          </div>
        )}
      </div>
    </div>
  );
}

export default function LiveReadings() {
  const [sensorData, setSensorData] = useState({ ph: null, tds: null, turb: null, temp: null });
  const [lastUpdate, setLastUpdate] = useState(null);
  const [isConnected, setIsConnected] = useState(true);

  useEffect(() => {
    let cancelled = false;
    
    async function fetchData() {
      try {
        const data = await getSensors();
        if (!cancelled) {
          setSensorData(data);
          setLastUpdate(new Date());
          setIsConnected(true);
        }
      } catch (error) {
        console.error('Error fetching sensor data:', error);
        if (!cancelled) {
          setIsConnected(false);
        }
      }
    }

    // Initial fetch
    fetchData();
    
    // Set up polling every 2 seconds
    const interval = setInterval(fetchData, 2000);
    
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-800">Live Sensor Readings</h2>
        <div className="flex items-center gap-2">
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
          <span className="text-sm text-gray-600">
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
          {lastUpdate && (
            <span className="text-xs text-gray-500">
              Last update: {lastUpdate.toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {Object.entries(SENSOR_CONFIG).map(([key, config]) => (
          <SensorCard
            key={key}
            sensorKey={key}
            value={sensorData[key]}
            config={config}
          />
        ))}
      </div>
      
      {sensorData.error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex items-center gap-2">
            <span className="text-red-500">⚠️</span>
            <span className="text-red-700 font-medium">Error:</span>
            <span className="text-red-600">{sensorData.error}</span>
          </div>
        </div>
      )}
    </div>
  );
}
