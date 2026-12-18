import React, { useState, useEffect, useCallback } from 'react';
import { trafficService, cameraService } from '../services/api';
import { History, Clock, Download } from 'lucide-react';

const TrafficHistory = () => {
  const [records, setRecords] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [cameraFilter, setCameraFilter] = useState('');
  const [limit, setLimit] = useState(50);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    cameraService.getAll().then((res) => setCameras(res.data.cameras || [])).catch(console.error);
  }, []);

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await trafficService.getHistory(cameraFilter || null, limit);
      setRecords(res.data.records || []);
    } catch (error) {
      console.error('Failed to fetch history', error);
    } finally {
      setLoading(false);
    }
  }, [cameraFilter, limit]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  const handleExportCsv = async () => {
    try {
      const res = await trafficService.exportCsv(cameraFilter || null, Math.max(limit, 500));
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'traffic_history.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Failed to export CSV', error);
    }
  };

  const getCongestionBadge = (level) => {
    const map = {
      CRITICAL: 'bg-red-500/20 text-red-400',
      HIGH: 'bg-orange-500/20 text-orange-400',
      MODERATE: 'bg-yellow-500/20 text-yellow-400',
      LOW: 'bg-green-500/20 text-green-400',
    };
    return map[level] || map.LOW;
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <History className="mr-3 w-6 h-6 text-blue-500" /> Traffic History
        </h1>
        <div className="flex items-center gap-3 flex-wrap">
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
          <select
            value={limit}
            onChange={(e) => setLimit(parseInt(e.target.value, 10))}
            className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm outline-none"
          >
            <option value={25}>Last 25</option>
            <option value={50}>Last 50</option>
            <option value={100}>Last 100</option>
          </select>
          <button
            onClick={handleExportCsv}
            className="px-3 py-2 bg-gray-800 hover:bg-gray-700 border border-gray-700 text-white rounded-lg text-sm flex items-center gap-2 transition-colors"
          >
            <Download className="w-4 h-4" /> Export CSV
          </button>
        </div>
      </div>

      <div className="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden shadow-lg">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-900 text-gray-400 uppercase text-xs tracking-wider">
              <tr>
                <th className="px-5 py-4">Timestamp</th>
                <th className="px-5 py-4">Camera</th>
                <th className="px-5 py-4">Total</th>
                <th className="px-5 py-4">Cars</th>
                <th className="px-5 py-4">Motorcycles</th>
                <th className="px-5 py-4">Buses</th>
                <th className="px-5 py-4">Trucks</th>
                <th className="px-5 py-4">Bicycles</th>
                <th className="px-5 py-4">Density</th>
                <th className="px-5 py-4">Congestion</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {loading ? (
                <tr>
                  <td colSpan={10} className="px-5 py-10 text-center text-gray-500">
                    Loading history...
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-5 py-10 text-center text-gray-500">
                    No traffic records found. Start monitoring to generate history.
                  </td>
                </tr>
              ) : (
                records.map((rec, i) => (
                  <tr key={rec.id || i} className="hover:bg-gray-800/50 transition-colors">
                    <td className="px-5 py-3 text-gray-300 whitespace-nowrap flex items-center">
                      <Clock className="w-3 h-3 mr-1.5 text-gray-500" />
                      {new Date(rec.timestamp).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 text-white font-medium">
                      {rec.camera_name || `Cam #${rec.camera_id}`}
                    </td>
                    <td className="px-5 py-3 text-white font-bold">{rec.total_vehicles}</td>
                    <td className="px-5 py-3 text-gray-300">{rec.cars}</td>
                    <td className="px-5 py-3 text-gray-300">{rec.motorcycles}</td>
                    <td className="px-5 py-3 text-gray-300">{rec.buses}</td>
                    <td className="px-5 py-3 text-gray-300">{rec.trucks}</td>
                    <td className="px-5 py-3 text-gray-300">{rec.bicycles}</td>
                    <td className="px-5 py-3 text-white font-medium">{rec.density}%</td>
                    <td className="px-5 py-3">
                      <span className={`px-2.5 py-1 rounded text-xs font-bold ${getCongestionBadge(rec.congestion_level)}`}>
                        {rec.congestion_level}
                      </span>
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

export default TrafficHistory;
