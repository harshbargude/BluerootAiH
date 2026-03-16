import React, { useState } from 'react';
import '/src/App.css'
import RealtimeCharts from './components/RealtimeCharts.jsx'
import Controls from './components/Controls.jsx'
import LiveReadings from './components/LiveReadings.jsx'
import ApiTest from './components/ApiTest.jsx'
import LiveCamera from './components/LiveCamera.jsx'

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');

  function renderActiveTab() {
    if (activeTab === 'dashboard') {
      return (
        <>
          <LiveReadings />
          <RealtimeCharts />
        </>
      );
    }
    if (activeTab === 'controls') return <Controls />;
    if (activeTab === 'camera') return <LiveCamera />;
    return null;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="max-w-7xl mx-auto p-4 md:p-6 space-y-8">
        {/* Header */}
        <header className="text-center space-y-2">
          <div className="flex items-center justify-center gap-3">
            <span className="text-4xl">🌱</span>
            <h1 className="text-3xl md:text-4xl font-bold text-gray-800">
              BlueRoot AI
            </h1>
          </div>
          <p className="text-gray-600 text-lg">
            Smart Water Quality Monitoring System
          </p>
          <div className="w-24 h-1 bg-gradient-to-r from-blue-500 to-green-500 mx-auto rounded-full"></div>
        </header>

        {/* Navigation Tabs */}
        <nav className="flex flex-wrap items-center justify-center gap-2 md:gap-3">
          {[
            { key: 'dashboard', label: 'Readings + Charts' },
            { key: 'controls', label: 'Controls' },
            { key: 'camera', label: 'Camera' },
          ].map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-2 rounded-full text-sm font-medium border transition-all ${
                activeTab === tab.key
                  ? 'bg-white border-blue-300 text-blue-700 shadow-sm'
                  : 'bg-white/60 border-gray-200 text-gray-700 hover:bg-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>

        {/* Active Tab Content */}
        {renderActiveTab()}

        {/* API Test - Development Only */}
        {process.env.NODE_ENV === 'development' && <ApiTest />}

        {/* Footer */}
        <footer className="text-center py-8 border-t border-gray-200">
          <div className="text-gray-500 text-sm">
            <p>&copy; 2025 BlueRoot AI - Smart Agriculture Solutions</p>
            <p className="mt-1">Real-time water quality monitoring for optimal plant growth</p>
          </div>
        </footer>
      </div>
    </div>
  )
}

export default App