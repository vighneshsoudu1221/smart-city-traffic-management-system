import React, { useState, useEffect } from 'react';
import { cameraService } from '../services/api';
import { Camera, Plus, Edit2, Trash2, Power, MapPin, Link as LinkIcon, Save, X } from 'lucide-react';

const CameraManagement = () => {
  const [cameras, setCameras] = useState([]);
  const [isEditing, setIsEditing] = useState(false);
  const [editingCam, setEditingCam] = useState(null);

  const initialFormState = {
    name: '', location: '', source_type: 'WEBCAM', source_url: '0', capacity: 30
  };
  const [formData, setFormData] = useState(initialFormState);

  useEffect(() => {
    fetchCameras();
  }, []);

  const fetchCameras = async () => {
    try {
      const res = await cameraService.getAll();
      setCameras(res.data.cameras);
    } catch (e) {
      console.error(e);
    }
  };

  const handleDelete = async (id) => {
    if(window.confirm('Are you sure you want to delete this camera?')) {
      try {
        await cameraService.delete(id);
        fetchCameras();
      } catch (e) { console.error(e); }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingCam) {
        await cameraService.update(editingCam.id, formData);
      } else {
        await cameraService.create(formData);
      }
      setIsEditing(false);
      setEditingCam(null);
      setFormData(initialFormState);
      fetchCameras();
    } catch (e) {
      console.error(e);
    }
  };

  const openEdit = (cam) => {
    setEditingCam(cam);
    setFormData({
      name: cam.name, location: cam.location, source_type: cam.source_type, source_url: cam.source_url, capacity: cam.capacity
    });
    setIsEditing(true);
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white flex items-center">
          <Camera className="mr-3 w-6 h-6 text-blue-500" /> Camera Management
        </h1>
        <button 
          onClick={() => {setIsEditing(true); setEditingCam(null); setFormData(initialFormState);}}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center"
        >
          <Plus className="w-4 h-4 mr-2" /> Add Camera
        </button>
      </div>

      {isEditing && (
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-6 mb-6">
          <h2 className="text-lg font-semibold text-white mb-4">{editingCam ? 'Edit Camera' : 'Add New Camera'}</h2>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-1">Name</label>
              <input required type="text" value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-1">Location</label>
              <input required type="text" value={formData.location} onChange={e => setFormData({...formData, location: e.target.value})} className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-1">Source Type</label>
              <select value={formData.source_type} onChange={e => setFormData({...formData, source_type: e.target.value})} className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white">
                <option value="WEBCAM">Webcam</option>
                <option value="VIDEO_FILE">Video File</option>
                <option value="RTSP">RTSP Stream</option>
                <option value="HTTP">HTTP Stream</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-1">Source URL / Index</label>
              <input required type="text" value={formData.source_url} onChange={e => setFormData({...formData, source_url: e.target.value})} className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-1">Road Capacity (Vehicles)</label>
              <input required type="number" min="1" value={formData.capacity} onChange={e => setFormData({...formData, capacity: e.target.value})} className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white" />
            </div>
            <div className="col-span-1 md:col-span-2 flex justify-end gap-3 mt-4">
              <button type="button" onClick={() => setIsEditing(false)} className="px-4 py-2 border border-gray-600 rounded text-gray-300 hover:bg-gray-700 transition">Cancel</button>
              <button type="submit" className="px-4 py-2 bg-blue-600 rounded text-white hover:bg-blue-700 flex items-center transition"><Save className="w-4 h-4 mr-2" /> Save</button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {cameras.map(cam => (
          <div key={cam.id} className="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden shadow-lg flex flex-col">
            <div className="p-5 flex-1">
              <div className="flex justify-between items-start mb-4">
                <h3 className="text-lg font-bold text-white">{cam.name}</h3>
                <span className={`px-2 py-1 rounded text-xs font-bold ${
                  cam.status === 'ONLINE' || cam.status === 'PROCESSING' ? 'bg-green-500/20 text-green-400' : 
                  cam.status === 'ERROR' ? 'bg-red-500/20 text-red-400' : 'bg-gray-700 text-gray-400'
                }`}>
                  {cam.status}
                </span>
              </div>
              <div className="space-y-2 text-sm text-gray-400">
                <p className="flex items-center"><MapPin className="w-4 h-4 mr-2" /> {cam.location}</p>
                <p className="flex items-center"><Camera className="w-4 h-4 mr-2" /> Type: {cam.source_type}</p>
                <p className="flex items-center"><LinkIcon className="w-4 h-4 mr-2" /> Src: <span className="truncate max-w-[200px] inline-block ml-1" title={cam.source_url}>{cam.source_url}</span></p>
                <p className="flex items-center"><Activity className="w-4 h-4 mr-2" /> Cap: {cam.capacity} vehicles</p>
              </div>
            </div>
            <div className="bg-gray-900 p-3 border-t border-gray-700 flex justify-end gap-2">
              <button onClick={() => openEdit(cam)} className="p-2 text-blue-400 hover:bg-gray-800 rounded transition" title="Edit"><Edit2 className="w-4 h-4" /></button>
              <button onClick={() => handleDelete(cam.id)} className="p-2 text-red-400 hover:bg-gray-800 rounded transition" title="Delete"><Trash2 className="w-4 h-4" /></button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default CameraManagement;
