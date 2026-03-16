import React, { useState } from 'react';
import { API_BASE_URL } from '../api/client';

// const STREAM_URL = `${API_BASE_URL}/video`;
const STREAM_URL = `http://10.236.248.223:4747/video`;
const SNAPSHOT_URL = `${API_BASE_URL}/api/camera/snapshot`;

export default function LiveCamera() {
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState(null);
  const [isSnapshotting, setIsSnapshotting] = useState(false);

  function reloadStream() {
    setError(null);
    setRefreshKey((key) => key + 1);
  }

  async function grabSnapshot() {
    try {
      setIsSnapshotting(true);
      const response = await fetch(`${SNAPSHOT_URL}?t=${Date.now()}`);
      if (!response.ok) throw new Error('Failed to fetch snapshot');
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `camera-snapshot-${new Date().toISOString()}.jpg`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Snapshot error:', err);
      setError('Camera snapshot failed');
    } finally {
      setIsSnapshotting(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
        <div>
          <h2 className="text-xl font-bold text-gray-800">Live Camera</h2>
          <p className="text-sm text-gray-500">Streaming directly from your DroidCam/IP Webcam feed.</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={reloadStream}
            className="px-3 py-2 text-sm rounded-md border bg-white hover:bg-gray-50 border-gray-200 text-gray-700"
          >
            Reload Stream
          </button>
          <button
            onClick={grabSnapshot}
            disabled={isSnapshotting}
            className="px-3 py-2 text-sm rounded-md border bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-50"
          >
            {isSnapshotting ? 'Capturing…' : 'Save Snapshot'}
          </button>
        </div>
      </div>

      <div className="rounded-lg border border-gray-200 p-4 bg-white shadow-sm">
        <div className="aspect-video w-full bg-black rounded-lg overflow-hidden">
          <img
            key={refreshKey}
            src={`${STREAM_URL}?v=${refreshKey}`}
            alt="Live camera feed"
            className="h-full w-full object-contain"
            onError={() => setError('Camera stream unavailable')}
          />
        </div>
        {error ? (
          <p className="mt-2 text-sm text-red-600">{error}</p>
        ) : (
          <p className="mt-2 text-sm text-gray-500">
            MJPEG stream served from <code>/api/camera/stream</code>. Press reload if the feed stalls.
          </p>
        )}
      </div>
    </div>
  );
}

