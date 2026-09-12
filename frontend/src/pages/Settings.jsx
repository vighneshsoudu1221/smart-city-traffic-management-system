import React from 'react';
import { Settings as SettingsIcon, Save } from 'lucide-react';

const Settings = () => {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <SettingsIcon className="mr-3 w-6 h-6 text-blue-500" /> System Settings
        </h1>
        <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center">
          <Save className="w-4 h-4 mr-2" /> Save Changes
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
          <h2 className="text-lg font-semibold text-white mb-4 border-b border-gray-700 pb-2">Computer Vision Engine</h2>
          <div className="space-y-4 text-sm text-gray-300">
            <div>
              <label className="block mb-1">YOLO Confidence Threshold (%)</label>
              <input type="range" min="10" max="95" defaultValue="35" className="w-full" />
              <div className="text-right text-xs text-gray-400">35%</div>
            </div>
            <div>
              <label className="block mb-1">Processing FPS Limit</label>
              <select className="w-full bg-gray-900 border border-gray-700 rounded p-2">
                <option value="5">5 FPS (Low Resource)</option>
                <option value="15" selected>15 FPS (Balanced)</option>
                <option value="30">30 FPS (High Performance)</option>
              </select>
            </div>
            <div>
              <label className="block mb-1">YOLO Model Path</label>
              <input type="text" defaultValue="yolov8n.pt" disabled className="w-full bg-gray-900 border border-gray-700 rounded p-2 opacity-50" />
            </div>
          </div>
        </div>

        <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
          <h2 className="text-lg font-semibold text-white mb-4 border-b border-gray-700 pb-2">Traffic Engine & Alerts</h2>
          <div className="space-y-4 text-sm text-gray-300">
            <div>
              <label className="block mb-1">Default Road Capacity (Vehicles per frame)</label>
              <input type="number" defaultValue="30" className="w-full bg-gray-900 border border-gray-700 rounded p-2" />
            </div>
            <div>
              <label className="block mb-1">Congestion Alert Persistence (Seconds)</label>
              <input type="number" defaultValue="10" className="w-full bg-gray-900 border border-gray-700 rounded p-2" />
              <p className="text-xs text-gray-500 mt-1">Time high traffic must persist before triggering an alert.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;
