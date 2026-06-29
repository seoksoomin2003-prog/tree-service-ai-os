import axios from 'axios';

const isServer = typeof window === 'undefined';
const API_BASE_URL = isServer
  ? process.env.NEXT_SERVER_API_URL || 'http://api:4000/api/v1'
  : process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('jwt_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('jwt_token');
        localStorage.removeItem('tenant_id');
        localStorage.removeItem('user_data');
        const localeMatch = window.location.pathname.match(/^\/([a-z]{2})(?:\/|$)/i);
        const localePrefix = localeMatch ? `/${localeMatch[1]}` : '/en';
        window.location.href = `${localePrefix}/auth/login`;
      }
    }
    return Promise.reject(error);
  }
);
