import React, { useState, useEffect, useCallback } from 'react';
import { alertService, cameraService } from '../services/api';
import { useSocket } from '../context/SocketContext';
import { useAuth } from '../context/AuthContext';
import { Bell, CheckCircle, Clock, MapPin, Filter } from 'lucide-react';

const AlertsPage = () => {
  const [alerts, setAlerts] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [cameraFilter, setCameraFilter] = useState('');
  const { socket } = useSocket();
  const { user } = useAuth();
  const canResolve = user?.role === 'ADMIN' || user?.role === 'OPERATOR';

  const fetchAlerts = useCallback(async () => {
    try {
      const res = await alertService.getAll(statusFilter || null, severityFilter || null, cameraFilter || null);
      setAlerts(res.data.alerts || []);
    } catch (error) {
      console.error('Failed to fetch alerts', error);
    }
  }, [statusFilter, severityFilter, cameraFilter]);

  useEffect(() => {
    fetchAlerts();
    cameraService.getAll().then((res) => setCameras(res.data.cameras || [])).catch(console.error);
  }, [fetchAlerts]);

  useEffect(() => {
    if (!socket) return undefined;

    const handleAlertCreated = (alert) => {
      setAlerts((prev) => [alert, ...prev]);
    };
    const handleAlertUpdated = (updated) => {
      setAlerts((prev) => prev.map((a) => (a.id === updated.id ? updated : a)));
    };

    socket.on('alert_created', handleAlertCreated);
    socket.on('alert_updated', handleAlertUpdated);

    return () => {
      socket.off('alert_created', handleAlertCreated);
      socket.off('alert_updated', handleAlertUpdated);
    };
  }, [socket]);

  const handleResolve = async (id) => {
    try {
      await alertService.resolve(id);
      setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, status: 'RESOLVED' } : a)));
    } catch (error) {
      console.error('Failed to resolve alert', error);
    }
  };

  const handleResolveAll = async () => {
    try {
      await alertService.resolveAll();
      fetchAlerts();
    } catch (error) {
      console.error('Failed to resolve all alerts', error);
    }
  };

  const getSeverityBadge = (severity) => {
    const map = {
      CRITICAL: 'bg-red-500/20 text-red-400 border border-red-500/30',
      HIGH: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
      MODERATE: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
      LOW: 'bg-green-500/20 text-green-400 border border-green-500/30',
    };
    return map[severity] || map.LOW;
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <Bell className="mr-3 w-6 h-6 text-orange-500" /> Alerts Center
        </h1>
        {canResolve && (
          <button
            onClick={handleResolveAll}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center"
          >
            <CheckCircle className="w-4 h-4 mr-2" /> Resolve All Active
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4 flex-wrap">
        <div className="flex items-center gap-2 text-gray-400 text-sm">
          <Filter className="w-4 h-4" /> Filters:
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm outline-none"
        >
          <option value="">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="RESOLVED">Resolved</option>
        </select>
        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm outline-none"
        >
          <option value="">All Severity</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MODERATE">Moderate</option>
          <option value="LOW">Low</option>
        </select>
        <select
          value={cameraFilter}
          onChange={(e) => setCameraFilter(e.target.value)}
          className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm outline-none"
        >
          <option value="">All Cameras</option>
          {cameras.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>

      {/* Alerts Table */}
      <div className="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden shadow-lg">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-900 text-gray-400 uppercase text-xs tracking-wider">
              <tr>
                <th className="px-5 py-4">Severity</th>
                <th className="px-5 py-4">Type</th>
                <th className="px-5 py-4">Camera</th>
                <th className="px-5 py-4">Message</th>
                <th className="px-5 py-4">Time</th>
                <th className="px-5 py-4">Status</th>
                <th className="px-5 py-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-5 py-10 text-center text-gray-500">
                    No alerts found matching the selected filters.
                  </td>
                </tr>
              ) : (
                alerts.map((alert) => (
                  <tr key={alert.id} className="hover:bg-gray-800/50 transition-colors">
                    <td className="px-5 py-4">
                      <span className={`px-2.5 py-1 rounded text-xs font-bold ${getSeverityBadge(alert.severity)}`}>
                        {alert.severity}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-gray-300">{alert.alert_type}</td>
                    <td className="px-5 py-4">
                      <div className="flex flex-col">
                        <span className="text-white font-medium">{alert.camera_name}</span>
                        <span className="text-xs text-gray-500 flex items-center mt-0.5">
                          <MapPin className="w-3 h-3 mr-1" />
                          {alert.location}
                        </span>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-gray-300 max-w-xs truncate" title={alert.message}>
                      {alert.message}
                    </td>
                    <td className="px-5 py-4 text-gray-400 whitespace-nowrap flex items-center">
                      <Clock className="w-3 h-3 mr-1.5" />
                      {new Date(alert.timestamp).toLocaleString()}
                    </td>
                    <td className="px-5 py-4">
                      <span
                        className={`px-2 py-1 rounded text-xs font-bold ${
                          alert.status === 'ACTIVE' ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'
                        }`}
                      >
                        {alert.status}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      {alert.status === 'ACTIVE' && canResolve && (
                        <button
                          onClick={() => handleResolve(alert.id)}
                          className="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white rounded text-xs font-medium transition-colors"
                        >
                          Resolve
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default AlertsPage;
