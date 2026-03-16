import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, Legend, Area, AreaChart } from 'recharts';
import { getSensors } from '../api/client';
import ChatAssistant from './ChatAssistant';

const HISTORY_LIMIT = 150; // 5 minutes @ 2s polling
const CHART_COLORS = {
  ph: '#3b82f6',
  tds: '#22c55e', 
  turb: '#f59e0b',
  temp: '#ef4444'
};

function formatTime(ts) {
  const d = new Date(ts);
  return d.toLocaleTimeString();
}

function CustomTooltip({ active, payload, label }) {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
        <p className="font-medium text-gray-800">{`Time: ${label}`}</p>
        {payload.map((entry, index) => (
          <p key={index} style={{ color: entry.color }} className="text-sm">
            {`${entry.name}: ${entry.value?.toFixed(2) || 'N/A'} ${entry.unit || ''}`}
          </p>
        ))}
      </div>
    );
  }
  return null;
}

function ChartCard({ title, yLabel, dataKey, data, stroke, unit, goodRange, warningRange }) {
  const [isExpanded, setIsExpanded] = useState(false);
  
  // Calculate current value and status
  const currentValue = data.length > 0 ? data[data.length - 1]?.[dataKey] : null;
  const statusColor = currentValue !== null && currentValue !== undefined ? 
    (currentValue >= goodRange[0] && currentValue <= goodRange[1] ? 'green' :
     currentValue >= warningRange[0] && currentValue <= warningRange[1] ? 'yellow' : 'red') : 'gray';

  return (
    <div className="rounded-lg border border-gray-200 p-4 shadow-sm bg-white hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <h3 className="font-semibold text-gray-800">{title}</h3>
          <div className={`w-2 h-2 rounded-full ${
            statusColor === 'green' ? 'bg-green-500' :
            statusColor === 'yellow' ? 'bg-yellow-500' :
            statusColor === 'red' ? 'bg-red-500' :
            'bg-gray-400'
          }`}></div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-600">
            {currentValue !== null && currentValue !== undefined ? 
              `${currentValue.toFixed(2)} ${unit}` : 'N/A'
            }
          </span>
          <button 
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-gray-500 hover:text-gray-700 text-sm"
          >
            {isExpanded ? 'Collapse' : 'Expand'}
          </button>
        </div>
      </div>
      
      <div className={`transition-all duration-300 ${isExpanded ? 'h-80' : 'h-48'}`}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id={`gradient-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={stroke} stopOpacity={0.3}/>
                <stop offset="95%" stopColor={stroke} stopOpacity={0.1}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis 
              dataKey="time" 
              minTickGap={24}
              tick={{ fontSize: 12 }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis 
              width={48} 
              domain={['dataMin', 'dataMax']} 
              label={{ value: yLabel, angle: -90, position: 'insideLeft' }}
              tick={{ fontSize: 12 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey={dataKey}
              stroke={stroke}
              strokeWidth={2}
              fill={`url(#gradient-${dataKey})`}
              dot={false}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      
      {isExpanded && (
        <div className="mt-3 text-xs text-gray-600">
          <div className="flex justify-between">
            <span>Good range: {goodRange[0]}-{goodRange[1]} {unit}</span>
            <span>Warning range: {warningRange[0]}-{warningRange[1]} {unit}</span>
          </div>
        </div>
      )}
    </div>
  );
}

export default function RealtimeCharts({ pollMs = 2000 }) {
  const [history, setHistory] = useState([]);
  const [isConnected, setIsConnected] = useState(true);
  const [lastUpdate, setLastUpdate] = useState(null);
  const timerRef = useRef(null);

  const fetchData = useCallback(async () => {
    try {
      const s = await getSensors();
      const point = {
        ts: Date.now(),
        ph: s.ph ?? null,
        tds: s.tds ?? null,
        turb: s.turb ?? null,
        temp: s.temp ?? null,
      };
      
      setHistory(prev => {
        const next = [...prev, point];
        if (next.length > HISTORY_LIMIT) next.shift();
        return next;
      });
      
      setIsConnected(true);
      setLastUpdate(new Date());
    } catch (error) {
      console.error('[Sensor API] Error:', error);
      setIsConnected(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    
    // Immediate fetch
    fetchData();
    
    // Set up polling
    timerRef.current = setInterval(fetchData, pollMs);
    
    return () => {
      cancelled = true;
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [fetchData, pollMs]);

  const data = useMemo(() => {
    return history.map(p => ({
      time: formatTime(p.ts),
      ph: p.ph,
      tds: p.tds,
      turbidity: p.turb,
      temperature: p.temp,
    }));
  }, [history]);

  const chartConfigs = [
    {
      title: 'pH Level',
      yLabel: 'pH',
      dataKey: 'ph',
      stroke: CHART_COLORS.ph,
      unit: 'pH',
      goodRange: [6.5, 8.5],
      warningRange: [6.0, 9.0]
    },
    {
      title: 'TDS (Total Dissolved Solids)',
      yLabel: 'ppm',
      dataKey: 'tds',
      stroke: CHART_COLORS.tds,
      unit: 'ppm',
      goodRange: [0, 500],
      warningRange: [0, 1000]
    },
    {
      title: 'Turbidity',
      yLabel: 'NTU',
      dataKey: 'turbidity',
      stroke: CHART_COLORS.turb,
      unit: 'NTU',
      goodRange: [0, 1],
      warningRange: [0, 5]
    },
    {
      title: 'Temperature',
      yLabel: '°C',
      dataKey: 'temperature',
      stroke: CHART_COLORS.temp,
      unit: '°C',
      goodRange: [18, 25],
      warningRange: [15, 30]
    }
  ];

  const latestPoint = history.length > 0 ? history[history.length - 1] : null;


  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-800">Real-time Charts</h2>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
            <span className="text-sm text-gray-600">
              {isConnected ? 'Live' : 'Offline'}
            </span>
          </div>
          {lastUpdate && (
            <span className="text-xs text-gray-500">
              Updated: {lastUpdate.toLocaleTimeString()}
            </span>
          )}
          <span className="text-xs text-gray-500">
            {history.length} data points
          </span>
        </div>
      </div>
      
      <div className="grid gap-6 md:grid-cols-2">
        {chartConfigs.map((config) => (
          <ChartCard
            key={config.dataKey}
            title={config.title}
            yLabel={config.yLabel}
            dataKey={config.dataKey}
            data={data}
            stroke={config.stroke}
            unit={config.unit}
            goodRange={config.goodRange}
            warningRange={config.warningRange}
          />
        ))}
      </div>

      <ChatAssistant latestReading={latestPoint} />
    </div>
  );
}