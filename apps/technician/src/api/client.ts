import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Job } from '../types';

const API_BASE_URL = 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(async (config) => {
  const token = await AsyncStorage.getItem('@jwt_token');
  const tenantId = await AsyncStorage.getItem('@tenant_id');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (tenantId) {
    config.headers['X-Tenant-ID'] = tenantId;
  }
  return config;
});

let isRefreshing = false;
let failedQueue: any[] = [];

const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach(prom => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise(function(resolve, reject) {
          failedQueue.push({ resolve, reject });
        }).then(token => {
          originalRequest.headers['Authorization'] = 'Bearer ' + token;
          return apiClient(originalRequest);
        }).catch(err => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const tenantId = await AsyncStorage.getItem('@tenant_id');
        // Call refresh endpoint
        const res = await axios.post(`${API_BASE_URL}/refresh`, {}, {
          headers: { 'X-Tenant-ID': tenantId }
        });
        const newToken = res.data.access_token;
        await AsyncStorage.setItem('@jwt_token', newToken);
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;
        originalRequest.headers['Authorization'] = `Bearer ${newToken}`;
        processQueue(null, newToken);
        return apiClient(originalRequest);
      } catch (err) {
        processQueue(err, null);
        // Force logout on refresh failure
        await AsyncStorage.removeItem('@jwt_token');
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);

export const api = {
  login: async (email: string, role: string, tenantId: string) => {
    // Standard OAuth2 password flow, but simulated with custom role/tenant payload if custom endpoint exists
    // Using standard OAuth2 form encoding for FastAPI
    const formData = new FormData();
    formData.append('username', email);
    formData.append('password', 'password'); // In a real app, collect password
    
    // We send tenantId in a custom header
    const response = await axios.post(`${API_BASE_URL}/login`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        'X-Tenant-ID': tenantId
      }
    });
    
    return {
      token: response.data.access_token,
      user: {
        id: 'user-id-1', // Should decode from JWT
        email,
        role,
        tenantId,
      }
    };
  },

  forgotPassword: async (email: string) => {
    const response = await axios.post(`${API_BASE_URL}/auth/forgot-password`, { email });
    return response.data;
  },

  getJobs: async (): Promise<Job[]> => {
    const response = await apiClient.get('/jobs');
    return response.data;
  },

  getJobDetail: async (jobId: string): Promise<Job> => {
    const response = await apiClient.get(`/jobs/${jobId}`);
    return response.data;
  },

  updateJobStatus: async (jobId: string, status: string) => {
    const response = await apiClient.put(`/jobs/${jobId}`, { status });
    return response.data;
  },

  uploadJobPhotos: async (jobId: string, type: 'before' | 'after', base64Image: string) => {
    // Create form data for FastAPI upload
    const formData = new FormData();
    // Simulate file from base64
    formData.append('file', {
      uri: `data:image/jpeg;base64,${base64Image}`,
      name: `photo_${type}.jpg`,
      type: 'image/jpeg'
    } as any);

    const response = await apiClient.post('/storage/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      }
    });
    return response.data;
  },

  triggerAIReport: async (jobId: string, species: string, location: string) => {
    const response = await apiClient.post(`/ai/assess`, { jobId, species, location });
    return response.data;
  }
};
