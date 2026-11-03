import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to attach JWT and Tenant ID
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('teamflow_access');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  const activeOrg = localStorage.getItem('teamflow_active_org');
  if (activeOrg) {
    try {
      const parsed = JSON.parse(activeOrg);
      if (parsed?.id) {
        config.headers['X-Organization-ID'] = parsed.id;
      }
    } catch (e) {
      // Ignore parse error
    }
  }

  return config;
});

// Response interceptor for token refresh & session expiration
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const refresh = localStorage.getItem('teamflow_refresh');
      if (refresh) {
        try {
          const res = await axios.post(`${api.defaults.baseURL}/auth/refresh/`, { refresh });
          localStorage.setItem('teamflow_access', res.data.access);
          originalRequest.headers.Authorization = `Bearer ${res.data.access}`;
          return api(originalRequest);
        } catch (refreshErr) {
          localStorage.removeItem('teamflow_access');
          localStorage.removeItem('teamflow_refresh');
          localStorage.removeItem('teamflow_user');
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;
