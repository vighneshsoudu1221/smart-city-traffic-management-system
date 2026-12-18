import React, { useEffect, useState, useCallback } from 'react';
import { useSocket } from '../context/SocketContext';
import { trafficService, alertService, cameraService } from '../services/api';
import KpiCards from '../components/KpiCards';
import CameraMap from '../components/CameraMap';
import { XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { AlertTriangle, Clock, MapPin } from 'lucide-react';
import { Link } from 'react-router-dom';

const Dashboard = () => {
  const { socket } = useSocket();
  const [summary, setSummary] = useState(null);
  const [activeAlerts, setActiveAlerts] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [liveData, setLiveData] = useState([]);

  const fetchDashboardData = useCallback(async () => {
    try {
      const [summaryRes, alertsRes, camerasRes] = await Promise.all([
        trafficService.getSummary(),
        alertService.getAll('ACTIVE'),
        cameraService.getAll(),
      ]);
      setSummary(summaryRes.data);
      setActiveAlerts(alertsRes.data.alerts.slice(0, 5));
      setCameras(camerasRes.data.cameras || []);
    } catch (error) {
      console.error('Failed to fetch dashboard data', error);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
    const interval = setInterval(fetchDashboardData, 10000);
    return () => clearInterval(interval);
  }, [fetchDashboardData]);

  useEffect(() => {
    if (!socket) return undefined;

    const handleTrafficUpdate = (data) => {
      setLiveData((prev) => {
        const newData = [
          ...prev,
          {
            time: new Date(data.timestamp).toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            }),
            vehicles: data.total,
            density: data.density,
          },
        ];
        return newData.slice(-20);
      });
    };

    const handleAlertCreated = (alert) => {
      setActiveAlerts((prev) => [alert, ...prev].slice(0, 5));
    };

    const handleCameraStatus = ({ camera_id, status }) => {
      setCameras((prev) =>
        prev.map((cam) => (cam.id === camera_id ? { ...cam, status } : cam))
      );
    };

    socket.on('traffic_update', handleTrafficUpdate);
    socket.on('alert_created', handleAlertCreated);
    socket.on('camera_status', handleCameraStatus);

    return () => {
      socket.off('traffic_update', handleTrafficUpdate);
      socket.off('alert_created', handleAlertCreated);
      socket.off('camera_status', handleCameraStatus);
    };
  }, [socket]);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">System Overview</h1>
        <Link
          to="/live"
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
        >
          Open Live Monitor
        </Link>
      </div>

      <KpiCards summary={summary} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 flex flex-col gap-6">
          {/* Live Traffic Chart */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-5 shadow-lg">
            <h3 className="text-lg font-semibold text-white mb-4">Live Traffic Volume</h3>
            <div className="h-[300px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={liveData.length > 0 ? liveData : [{ time: 'Now', vehicles: 0 }]}>
                  <defs>
                    <linearGradient id="colorVehicles" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" vertical={false} />
                  <XAxis dataKey="time" stroke="#9ca3af" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#9ca3af" fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '0.5rem' }}
                    itemStyle={{ color: '#fff' }}
                  />
                  <Area type="monotone" dataKey="vehicles" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorVehicles)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <CameraMap cameras={cameras} />
        </div>

        {/* Active Alerts Panel */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 flex flex-col shadow-lg">
          <div className="p-5 border-b border-gray-700 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white flex items-center">
              <AlertTriangle className="w-5 h-5 text-orange-500 mr-2" />
              Active Alerts
            </h3>
            <Link to="/alerts" className="text-sm text-blue-400 hover:text-blue-300">
              View All
            </Link>
          </div>
          <div className="p-4 flex-1 overflow-y-auto">
            {activeAlerts.length === 0 ? (
              <div className="text-center py-10 text-gray-500">
                <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-gray-800 mb-3 border border-gray-700">
                  <span className="text-green-500 text-xl">✓</span>
                </div>
                <p>No active alerts.</p>
                <p className="text-sm">Traffic conditions are normal.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {activeAlerts.map((alert) => (
                  <div
                    key={alert.id}
                    className="bg-gray-900 border border-gray-700 rounded-lg p-3 hover:border-gray-600 transition-colors"
                  >
                    <div className="flex items-start justify-between mb-2">
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-bold ${
                          alert.severity === 'CRITICAL'
                            ? 'bg-red-500/20 text-red-400'
                            : 'bg-orange-500/20 text-orange-400'
                        }`}
                      >
                        {alert.severity}
                      </span>
                      <span className="text-xs text-gray-500 flex items-center">
                        <Clock className="w-3 h-3 mr-1" />
                        {new Date(alert.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="text-sm text-gray-300 font-medium leading-tight mb-2">{alert.message}</p>
                    <p className="text-xs text-gray-500 flex items-center">
                      <MapPin className="w-3 h-3 mr-1" />
                      {alert.camera_name}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
