import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes('/auth/login')) {
      localStorage.removeItem('token');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const getCameraStreamUrl = (cameraId, cacheKey = 0) => {
  const token = localStorage.getItem('token') || '';
  const base = API_URL.endsWith('/') ? API_URL.slice(0, -1) : API_URL;
  const params = new URLSearchParams();
  if (token) params.set('token', token);
  if (cacheKey) params.set('t', String(cacheKey));
  return `${base}/cameras/${cameraId}/stream?${params.toString()}`;
};

export const authService = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  register: (name, email, password, role) => api.post('/auth/register', { name, email, password, role }),
  getCurrentUser: () => api.get('/auth/me'),
};

export const cameraService = {
  getAll: () => api.get('/cameras'),
  getById: (id) => api.get(`/cameras/${id}`),
  create: (data) => api.post('/cameras', data),
  update: (id, data) => api.put(`/cameras/${id}`, data),
  delete: (id) => api.delete(`/cameras/${id}`),
  startStream: (id) => api.post(`/cameras/${id}/start`),
  stopStream: (id) => api.post(`/cameras/${id}/stop`),
};

export const trafficService = {
  getLive: (cameraId = 1) => api.get(`/traffic/live?camera_id=${cameraId}`),
  getSummary: () => api.get('/traffic/summary'),
  getHistory: (cameraId = null, limit = 50) => {
    let url = `/traffic/history?limit=${limit}`;
    if (cameraId) url += `&camera_id=${cameraId}`;
    return api.get(url);
  },
  exportCsv: (cameraId = null, limit = 500) => {
    let url = `/traffic/export?limit=${limit}`;
    if (cameraId) url += `&camera_id=${cameraId}`;
    return api.get(url, { responseType: 'blob' });
  },
};

export const alertService = {
  getAll: (status = null, severity = null, cameraId = null) => {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    if (severity) params.append('severity', severity);
    if (cameraId) params.append('camera_id', cameraId);
    return api.get(`/alerts?${params.toString()}`);
  },
  resolve: (id) => api.post(`/alerts/${id}/resolve`),
  resolveAll: () => api.post('/alerts/resolve-all'),
};

export const analyticsService = {
  getAnalytics: (range = '7days', cameraId = null, startDate = null, endDate = null) => {
    const params = new URLSearchParams();
    params.append('range', range);
    if (cameraId) params.append('camera_id', cameraId);
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    return api.get(`/analytics?${params.toString()}`);
  },
};

export const settingsService = {
  get: () => api.get('/settings'),
  update: (data) => api.put('/settings', data),
};

export default api;
