import React, { useState, useEffect, useCallback } from 'react';
import { analyticsService, cameraService } from '../services/api';
import { BarChart3, Clock, AlertTriangle } from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell
} from 'recharts';

const COLORS = ['#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6', '#10b981'];

const Analytics = () => {
  const [range, setRange] = useState('7days');
  const [cameraId, setCameraId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [cameras, setCameras] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    cameraService.getAll().then((res) => setCameras(res.data.cameras || [])).catch(console.error);
  }, []);

  const fetchAnalytics = useCallback(async () => {
    if (range === 'custom' && (!startDate || !endDate)) return;
    setLoading(true);
    try {
      const res = await analyticsService.getAnalytics(
        range,
        cameraId || null,
        range === 'custom' ? startDate : null,
        range === 'custom' ? endDate : null
      );
      setAnalytics(res.data);
    } catch (error) {
      console.error('Failed to fetch analytics', error);
    } finally {
      setLoading(false);
    }
  }, [range, cameraId, startDate, endDate]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  const pieData = analytics?.vehicle_distribution
    ? Object.entries(analytics.vehicle_distribution)
        .filter(([, v]) => v > 0)
        .map(([name, value]) => ({ name: name.charAt(0).toUpperCase() + name.slice(1), value }))
    : [];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <BarChart3 className="mr-3 w-6 h-6 text-blue-500" /> Traffic Analytics
        </h1>
        <div className="flex items-center gap-3 flex-wrap">
          <select
            value={cameraId}
            onChange={(e) => setCameraId(e.target.value)}
            className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
          >
            <option value="">All Cameras</option>
            {cameras.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          {['today', 'yesterday', '7days', '30days', 'custom'].map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                range === r
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 text-gray-400 hover:bg-gray-700 border border-gray-700'
              }`}
            >
              {r === '7days' ? '7 Days' : r === '30days' ? '30 Days' : r.charAt(0).toUpperCase() + r.slice(1)}
            </button>
          ))}
          {range === 'custom' && (
            <div className="flex items-center gap-2">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm"
              />
              <span className="text-gray-400 text-sm">to</span>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm"
              />
            </div>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64 text-gray-500">Loading analytics...</div>
      ) : analytics ? (
        <>
          {/* Summary KPI Cards */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <p className="text-gray-400 text-sm mb-1">Avg Vehicles</p>
              <p className="text-2xl font-bold text-white">{analytics.summary.avg_vehicles}</p>
            </div>
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <p className="text-gray-400 text-sm mb-1">Max Vehicles</p>
              <p className="text-2xl font-bold text-white">{analytics.summary.max_vehicles}</p>
            </div>
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <p className="text-gray-400 text-sm mb-1">Avg / Peak Density</p>
              <p className="text-2xl font-bold text-white">
                {analytics.summary.avg_density}% / {analytics.summary.max_density}%
              </p>
            </div>
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <p className="text-gray-400 text-sm mb-1">Congestion Events</p>
              <p className="text-2xl font-bold text-orange-400 flex items-center">
                <AlertTriangle className="w-5 h-5 mr-2" />
                {analytics.summary.congestion_events}
              </p>
            </div>
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <p className="text-gray-400 text-sm mb-1">Peak Traffic</p>
              <p className="text-lg font-bold text-blue-400 flex items-center">
                <Clock className="w-4 h-4 mr-2 shrink-0" />
                {analytics.summary.peak_traffic_time}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Traffic Trend Line Chart */}
            <div className="lg:col-span-2 bg-gray-800 rounded-xl border border-gray-700 p-5">
              <h3 className="text-lg font-semibold text-white mb-4">Traffic Volume Trend</h3>
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics.chart_data}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" vertical={false} />
                    <XAxis dataKey="time" stroke="#9ca3af" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis stroke="#9ca3af" fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '0.5rem' }}
                      itemStyle={{ color: '#fff' }}
                    />
                    <Line type="monotone" dataKey="total_vehicles" stroke="#3b82f6" strokeWidth={2} dot={false} name="Vehicles" />
                    <Line type="monotone" dataKey="density" stroke="#f59e0b" strokeWidth={2} dot={false} name="Density %" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Vehicle Distribution Pie Chart */}
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-5">
              <h3 className="text-lg font-semibold text-white mb-4">Vehicle Distribution</h3>
              <div className="h-[300px]">
                {pieData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={pieData}
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={100}
                        paddingAngle={5}
                        dataKey="value"
                        label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      >
                        {pieData.map((_, i) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '0.5rem' }} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex items-center justify-center h-full text-gray-500">No data available</div>
                )}
              </div>
            </div>
          </div>
        </>
      ) : (
        <div className="flex items-center justify-center h-64 text-gray-500">
          No analytics data available. Start monitoring traffic to generate data.
        </div>
      )}
    </div>
  );
};

export default Analytics;
