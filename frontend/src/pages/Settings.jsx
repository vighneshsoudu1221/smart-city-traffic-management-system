import React, { useState, useEffect, useCallback } from 'react';
import { Settings as SettingsIcon, Save, CheckCircle, AlertCircle } from 'lucide-react';
import { settingsService } from '../services/api';
import { useAuth } from '../context/AuthContext';

const Settings = () => {
  const { user } = useAuth();
  const canEdit = user?.role === 'ADMIN' || user?.role === 'OPERATOR';

  const [form, setForm] = useState({
    confidence_threshold: 0.35,
    processing_fps: 15,
    default_road_capacity: 30,
    congestion_alert_hold_time: 10,
    yolo_model_path: 'yolov8n.pt',
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  const loadSettings = useCallback(async () => {
    setLoading(true);
    try {
      const res = await settingsService.get();
      if (res.data?.settings) {
        setForm(res.data.settings);
      }
    } catch (error) {
      setErrorMessage(error.response?.data?.error || 'Failed to load settings');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  const handleSave = async () => {
    if (!canEdit) return;
    setSaving(true);
    setStatusMessage('');
    setErrorMessage('');
    try {
      const res = await settingsService.update({
        confidence_threshold: Number(form.confidence_threshold),
        processing_fps: Number(form.processing_fps),
        default_road_capacity: Number(form.default_road_capacity),
        congestion_alert_hold_time: Number(form.congestion_alert_hold_time),
      });
      if (res.data?.settings) {
        setForm(res.data.settings);
      }
      setStatusMessage('Settings saved and applied to active streams.');
    } catch (error) {
      setErrorMessage(error.response?.data?.error || 'Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  const confidencePercent = Math.round(Number(form.confidence_threshold) * 100);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <SettingsIcon className="mr-3 w-6 h-6 text-blue-500" /> System Settings
        </h1>
        {canEdit && (
          <button
            onClick={handleSave}
            disabled={loading || saving}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors flex items-center"
          >
            <Save className="w-4 h-4 mr-2" /> {saving ? 'Saving...' : 'Save Changes'}
          </button>
        )}
      </div>

      {statusMessage && (
        <div className="bg-green-500/10 border border-green-500/40 text-green-400 px-4 py-3 rounded-lg text-sm flex items-center gap-2">
          <CheckCircle className="w-4 h-4 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {errorMessage && (
        <div className="bg-red-500/10 border border-red-500/40 text-red-400 px-4 py-3 rounded-lg text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {loading ? (
        <div className="text-gray-400 py-10 text-center">Loading settings...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-white mb-4 border-b border-gray-700 pb-2">
              Computer Vision Engine
            </h2>
            <div className="space-y-4 text-sm text-gray-300">
              <div>
                <label className="block mb-1">YOLO Confidence Threshold (%)</label>
                <input
                  type="range"
                  min="10"
                  max="95"
                  disabled={!canEdit}
                  value={confidencePercent}
                  onChange={(e) =>
                    setForm({ ...form, confidence_threshold: Number(e.target.value) / 100 })
                  }
                  className="w-full"
                />
                <div className="text-right text-xs text-gray-400">{confidencePercent}%</div>
              </div>
              <div>
                <label className="block mb-1">Processing FPS Limit</label>
                <select
                  disabled={!canEdit}
                  value={form.processing_fps}
                  onChange={(e) => setForm({ ...form, processing_fps: Number(e.target.value) })}
                  className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white"
                >
                  <option value={5}>5 FPS (Low Resource)</option>
                  <option value={15}>15 FPS (Balanced)</option>
                  <option value={30}>30 FPS (High Performance)</option>
                </select>
              </div>
              <div>
                <label className="block mb-1">YOLO Model Path</label>
                <input
                  type="text"
                  value={form.yolo_model_path}
                  disabled
                  className="w-full bg-gray-900 border border-gray-700 rounded p-2 opacity-60 text-gray-400"
                />
              </div>
            </div>
          </div>

          <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-white mb-4 border-b border-gray-700 pb-2">
              Traffic Engine & Alerts
            </h2>
            <div className="space-y-4 text-sm text-gray-300">
              <div>
                <label className="block mb-1">Default Road Capacity (Vehicles per frame)</label>
                <input
                  type="number"
                  min="1"
                  disabled={!canEdit}
                  value={form.default_road_capacity}
                  onChange={(e) =>
                    setForm({ ...form, default_road_capacity: Number(e.target.value) })
                  }
                  className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white"
                />
              </div>
              <div>
                <label className="block mb-1">Congestion Alert Persistence (Seconds)</label>
                <input
                  type="number"
                  min="1"
                  disabled={!canEdit}
                  value={form.congestion_alert_hold_time}
                  onChange={(e) =>
                    setForm({ ...form, congestion_alert_hold_time: Number(e.target.value) })
                  }
                  className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white"
                />
                <p className="text-xs text-gray-500 mt-1">
                  Time high traffic must persist before triggering an alert.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Settings;
