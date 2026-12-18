import React, { useState, useEffect, useCallback, useRef } from 'react';
import { cameraService, trafficService, getCameraStreamUrl } from '../services/api';
import { useSocket } from '../context/SocketContext';
import { useAuth } from '../context/AuthContext';
import { Video, Camera, Maximize, Pause, Play, Activity, AlertCircle } from 'lucide-react';

const LiveMonitoring = () => {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(null);
  const [telemetry, setTelemetry] = useState(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [streamKey, setStreamKey] = useState(1);
  const [streamError, setStreamError] = useState('');
  const videoContainerRef = useRef(null);
  const { socket } = useSocket();
  const { user } = useAuth();
  const canControlStream = user?.role === 'ADMIN' || user?.role === 'OPERATOR';

  const checkStreamStatus = useCallback(async (camId) => {
    try {
      const res = await trafficService.getLive(camId);
      if (res.data && res.data.timestamp) {
        setTelemetry(res.data);
      }
    } catch (e) {
      console.error(e);
    }
  }, []);

  const fetchCameras = useCallback(async () => {
    try {
      const res = await cameraService.getAll();
      const list = res.data.cameras || [];
      setCameras(list);
      if (list.length > 0) {
        // Prefer a video file camera if available when no webcam is attached, else first camera
        const preferred = list.find((c) => c.status === 'PROCESSING') || list.find((c) => c.source_type === 'VIDEO_FILE') || list[0];
        setSelectedCamera(preferred);
        setIsPlaying(preferred.status === 'PROCESSING' || preferred.status === 'ONLINE');
        checkStreamStatus(preferred.id);
      }
    } catch (error) {
      console.error('Failed to fetch cameras', error);
    }
  }, [checkStreamStatus]);

  useEffect(() => {
    fetchCameras();
  }, [fetchCameras]);

  useEffect(() => {
    if (!socket || !selectedCamera) return undefined;

    socket.emit('subscribe_camera', { camera_id: selectedCamera.id });

    const handleTelemetry = (data) => {
      if (data.camera_id === selectedCamera.id) {
        setTelemetry(data);
        setStreamError('');
      }
    };

    const handleCameraStatus = ({ camera_id, status }) => {
      setCameras((prev) => prev.map((c) => (c.id === camera_id ? { ...c, status } : c)));
      if (camera_id === selectedCamera.id) {
        if (status === 'ERROR') {
          setIsPlaying(false);
          setStreamError('Camera source is unavailable. Try selecting a Demo Traffic Video camera.');
        } else if (status === 'OFFLINE') {
          setIsPlaying(false);
        } else if (status === 'PROCESSING') {
          setIsPlaying(true);
          setStreamError('');
        }
      }
    };

    socket.on('traffic_update', handleTelemetry);
    socket.on('camera_status', handleCameraStatus);

    return () => {
      socket.off('traffic_update', handleTelemetry);
      socket.off('camera_status', handleCameraStatus);
    };
  }, [socket, selectedCamera]);

  const handleCameraChange = (e) => {
    const camId = parseInt(e.target.value, 10);
    const cam = cameras.find((c) => c.id === camId);
    setSelectedCamera(cam);
    setTelemetry(null);
    setStreamError('');
    setIsPlaying(cam?.status === 'PROCESSING' || cam?.status === 'ONLINE');
    setStreamKey((k) => k + 1);
    checkStreamStatus(camId);
  };

  const toggleStream = async () => {
    if (!selectedCamera) return;
    setStreamError('');
    try {
      if (isPlaying) {
        await cameraService.stopStream(selectedCamera.id);
        setIsPlaying(false);
      } else {
        await cameraService.startStream(selectedCamera.id);
        setStreamKey((k) => k + 1);
        setIsPlaying(true);
      }
    } catch (error) {
      setStreamError(error.response?.data?.error || 'Failed to toggle stream');
    }
  };

  const handleFullscreen = () => {
    if (!videoContainerRef.current) return;
    if (!document.fullscreenElement) {
      videoContainerRef.current.requestFullscreen?.().catch(console.error);
    } else {
      document.exitFullscreen?.().catch(console.error);
    }
  };

  const getDensityColor = (level) => {
    switch (level) {
      case 'CRITICAL':
        return 'text-red-500 bg-red-500/10 border-red-500/30';
      case 'HIGH':
        return 'text-orange-500 bg-orange-500/10 border-orange-500/30';
      case 'MODERATE':
        return 'text-yellow-500 bg-yellow-500/10 border-yellow-500/30';
      default:
        return 'text-green-500 bg-green-500/10 border-green-500/30';
    }
  };

  return (
    <div className="flex flex-col h-full gap-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <Video className="mr-3 w-6 h-6 text-blue-500" /> Live Feed
        </h1>
        <div className="flex items-center gap-4">
          <select
            className="bg-gray-800 border border-gray-700 text-white rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
            value={selectedCamera?.id || ''}
            onChange={handleCameraChange}
          >
            {cameras.map((cam) => (
              <option key={cam.id} value={cam.id}>
                {cam.name} - {cam.location}
              </option>
            ))}
          </select>
        </div>
      </div>

      {streamError && (
        <div className="bg-red-500/10 border border-red-500/40 text-red-300 px-4 py-3 rounded-lg text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{streamError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 flex-1 min-h-0">
        {/* Main Video Area */}
        <div
          ref={videoContainerRef}
          className="lg:col-span-3 bg-black rounded-xl border border-gray-800 flex flex-col overflow-hidden relative"
        >
          <div className="flex-1 flex items-center justify-center bg-gray-900 relative min-h-[360px]">
            {selectedCamera && isPlaying ? (
              <img
                key={`${selectedCamera.id}-${streamKey}`}
                src={getCameraStreamUrl(selectedCamera.id, streamKey)}
                alt={`Live stream from ${selectedCamera.name}`}
                className="w-full h-full object-contain"
                onError={() => {
                  setIsPlaying(false);
                  setStreamError('Unable to connect to camera video stream. Verify the video source or start the stream.');
                }}
                onLoad={() => {
                  setIsPlaying(true);
                  setStreamError('');
                }}
              />
            ) : selectedCamera ? (
              <div className="absolute inset-0 bg-black/60 flex items-center justify-center flex-col p-6 text-center">
                <Camera className="w-12 h-12 text-gray-500 mb-3" />
                <p className="text-white mb-4">Stream is paused or offline</p>
                {canControlStream && (
                  <button
                    onClick={toggleStream}
                    className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg flex items-center transition-colors"
                  >
                    <Play className="w-5 h-5 mr-2" /> Start Feed
                  </button>
                )}
              </div>
            ) : (
              <div className="text-gray-500 flex flex-col items-center">
                <Camera className="w-16 h-16 mb-4 opacity-50" />
                <p>Select a camera to view feed</p>
              </div>
            )}
          </div>

          <div className="bg-gray-900 p-4 border-t border-gray-800 flex items-center justify-between">
            <div className="flex items-center gap-4 text-sm text-gray-400">
              <span className="flex items-center">
                <Activity className={`w-4 h-4 mr-1 ${isPlaying ? 'text-green-500' : 'text-gray-500'}`} />
                {isPlaying ? 'YOLOv8 Active' : 'Standby'}
              </span>
              <span>{selectedCamera?.source_type}</span>
            </div>
            <div className="flex items-center gap-3">
              {canControlStream && (
                <button
                  onClick={toggleStream}
                  className="p-2 hover:bg-gray-800 rounded text-gray-300 hover:text-white transition-colors"
                  title={isPlaying ? 'Pause Stream' : 'Play Stream'}
                >
                  {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
                </button>
              )}
              <button
                onClick={handleFullscreen}
                className="p-2 hover:bg-gray-800 rounded text-gray-300 hover:text-white transition-colors"
                title="Fullscreen"
              >
                <Maximize className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>

        {/* Telemetry Sidebar */}
        <div className="flex flex-col gap-4 overflow-y-auto">
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
            <h3 className="text-lg font-semibold text-white mb-4">Real-Time Metrics</h3>

            {telemetry ? (
              <div className="space-y-6">
                <div>
                  <p className="text-sm text-gray-400 mb-1">Active Vehicles in Frame</p>
                  <p className="text-3xl font-bold text-white">{telemetry.total ?? telemetry.total_vehicles ?? 0}</p>
                </div>

                <div>
                  <p className="text-sm text-gray-400 mb-1">Cumulative Unique Detected</p>
                  <p className="text-2xl font-bold text-blue-400">{telemetry.cumulative_unique ?? 0}</p>
                </div>

                <div>
                  <div className="flex justify-between items-end mb-1">
                    <p className="text-sm text-gray-400">Traffic Density</p>
                    <span className="text-sm font-bold text-white">{telemetry.density}%</span>
                  </div>
                  <div className="w-full bg-gray-700 rounded-full h-2.5">
                    <div
                      className={`h-2.5 rounded-full ${
                        telemetry.density > 80
                          ? 'bg-red-500'
                          : telemetry.density > 60
                          ? 'bg-orange-500'
                          : telemetry.density > 30
                          ? 'bg-yellow-500'
                          : 'bg-green-500'
                      }`}
                      style={{ width: `${Math.min(telemetry.density, 100)}%` }}
                    />
                  </div>
                </div>

                <div
                  className={`p-3 rounded-lg border ${getDensityColor(
                    telemetry.congestion || telemetry.congestion_level
                  )} flex items-center justify-between`}
                >
                  <span className="font-medium">Congestion Level</span>
                  <span className="font-bold">{telemetry.congestion || telemetry.congestion_level}</span>
                </div>

                <div className="pt-4 border-t border-gray-700">
                  <h4 className="text-sm font-medium text-gray-300 mb-3">Vehicle Distribution</h4>
                  <div className="space-y-2 text-sm">
                    {Object.entries(telemetry.vehicles || {}).map(([type, count]) => (
                      <div key={type} className="flex justify-between items-center">
                        <span className="text-gray-400 capitalize">{type}</span>
                        <span className="font-medium text-white">{count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-gray-500">Waiting for telemetry data...</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default LiveMonitoring;
