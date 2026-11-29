import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { Platform } from 'react-native';
import { API_BASE_URL } from './config';
import { tokenStore } from './tokenStore';
import { mergeChecklist } from '../utils/job';
import {
  Client,
  ImageMetadata,
  Job,
  JobUpdate,
  PhotoAsset,
  RiskAnalysis,
  RiskAnalysisRequest,
  User,
} from '../types';

const TIMEOUT_MS = 30000;

// withCredentials lets the native cookie store carry the HttpOnly refresh_token
// cookie that /login sets and /refresh and /logout read.
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: TIMEOUT_MS,
});

let sessionExpiredHandler: (() => void) | null = null;

export function setSessionExpiredHandler(handler: (() => void) | null) {
  sessionExpiredHandler = handler;
}

async function expireSession() {
  await tokenStore.clear();
  sessionExpiredHandler?.();
}

function decodeBase64Url(input: string): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const clean = input.replace(/-/g, '+').replace(/_/g, '/').replace(/=+$/, '');
  let output = '';
  let buffer = 0;
  let bits = 0;
  for (const char of clean) {
    const index = chars.indexOf(char);
    if (index < 0) continue;
    buffer = (buffer << 6) | index;
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      output += String.fromCharCode((buffer >> bits) & 0xff);
    }
  }
  return output;
}

function expiresWithin(token: string, seconds: number): boolean {
  try {
    const payload = JSON.parse(decodeBase64Url(token.split('.')[1]));
    return typeof payload.exp === 'number' && payload.exp - Date.now() / 1000 < seconds;
  } catch {
    return false;
  }
}

const isUnauthorized = (error: unknown) =>
  axios.isAxiosError(error) && error.response?.status === 401;

let refreshing: Promise<string> | null = null;

// POST /refresh rotates the refresh cookie, so concurrent callers must share one call:
// a second call with the old cookie would trip the backend's reuse detection.
function refreshAccessToken(): Promise<string> {
  if (!refreshing) {
    refreshing = axios
      .post(`${API_BASE_URL}/refresh`, null, { withCredentials: true, timeout: TIMEOUT_MS })
      .then(async (res) => {
        const token: string | undefined = res.data?.access_token;
        if (!token) throw new Error('Refresh response did not include an access token');
        await tokenStore.setAccessToken(token);
        return token;
      })
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

apiClient.interceptors.request.use(async (config) => {
  let token = await tokenStore.getAccessToken();

  // The API answers an expired access token with 403 (or 400 when it cannot resolve
  // the tenant), not 401, so renew shortly before expiry instead of waiting for it.
  if (token && expiresWithin(token, 30)) {
    try {
      token = await refreshAccessToken();
    } catch (error) {
      if (isUnauthorized(error)) {
        await expireSession();
        throw error;
      }
      // Offline or server unreachable: send the request as is and let it fail normally.
    }
  }

  if (token) config.headers.Authorization = `Bearer ${token}`;
  const tenantId = await tokenStore.getTenantId();
  if (tenantId) config.headers['X-Tenant-ID'] = tenantId;
  return config;
});

function isExpiredTokenResponse(error: AxiosError<any>): boolean {
  const status = error.response?.status;
  if (status === 401) return true;
  return status === 403 && error.response?.data?.detail === 'Could not validate credentials';
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<any>) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retried?: boolean }) | undefined;
    if (!original || original._retried || !isExpiredTokenResponse(error)) {
      return Promise.reject(error);
    }
    if (!(await tokenStore.getAccessToken())) {
      return Promise.reject(error);
    }

    original._retried = true;
    try {
      await refreshAccessToken();
    } catch (refreshError) {
      if (isUnauthorized(refreshError)) await expireSession();
      return Promise.reject(refreshError);
    }
    return apiClient(original);
  }
);

// The API wraps every error as { error, detail }.
export function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) return 'Cannot reach the server. Check your connection.';
    const detail = (error.response.data as any)?.detail;
    if (typeof detail === 'string' && detail) return detail;
  } else if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}

export type LoginResult =
  | { status: 'ok'; user: User }
  | { status: 'mfa_required'; mfaToken: string };

interface TokenResponse {
  access_token: string;
  token_type: string;
  tenant_id: string | null;
  status?: string | null;
  mfa_token?: string | null;
}

async function startSession(data: TokenResponse): Promise<User> {
  await tokenStore.setSession(data.access_token, data.tenant_id);
  try {
    return await api.getProfile();
  } catch (error) {
    await tokenStore.clear();
    throw error;
  }
}

export const api = {
  // POST /login takes an OAuth2 password form; the tenant comes from the account.
  login: async (email: string, password: string): Promise<LoginResult> => {
    const body = `username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}`;
    const { data } = await axios.post<TokenResponse>(`${API_BASE_URL}/login`, body, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      withCredentials: true,
      timeout: TIMEOUT_MS,
    });
    if (data.status === 'mfa_required' && data.mfa_token) {
      return { status: 'mfa_required', mfaToken: data.mfa_token };
    }
    return { status: 'ok', user: await startSession(data) };
  },

  // POST /login/mfa accepts a TOTP code or a backup code.
  verifyMfa: async (mfaToken: string, code: string): Promise<User> => {
    const { data } = await axios.post<TokenResponse>(
      `${API_BASE_URL}/login/mfa`,
      { mfa_token: mfaToken, code },
      { withCredentials: true, timeout: TIMEOUT_MS }
    );
    return startSession(data);
  },

  // POST /logout revokes the server session named by the access token.
  logout: async () => {
    try {
      await apiClient.post('/logout');
    } finally {
      await tokenStore.clear();
    }
  },

  forgotPassword: async (email: string): Promise<{ message: string }> => {
    const { data } = await axios.post(`${API_BASE_URL}/forgot-password`, { email }, { timeout: TIMEOUT_MS });
    return data;
  },

  getProfile: async (): Promise<User> => {
    const { data } = await apiClient.get('/users/me');
    return {
      id: data.id,
      email: data.email,
      name: data.name ?? null,
      role: data.role,
      tenantId: data.tenant?.id,
      tenantName: data.tenant?.name ?? null,
      locale: data.tenant?.locale ?? null,
    };
  },

  // The trailing slash matters: FastAPI redirects /jobs to /jobs/ and the
  // Authorization header does not survive that redirect on every platform.
  getJobs: async (): Promise<Job[]> => {
    const { data } = await apiClient.get<Job[]>('/jobs/', { params: { limit: 100 } });
    return data;
  },

  getJobDetail: async (jobId: string): Promise<Job> => {
    const { data } = await apiClient.get<Job>(`/jobs/${jobId}`);
    return data;
  },

  updateJob: async (jobId: string, update: JobUpdate): Promise<Job> => {
    const { data } = await apiClient.put<Job>(`/jobs/${jobId}`, update);
    return data;
  },

  getClient: async (clientId: string): Promise<Client> => {
    const { data } = await apiClient.get<Client>(`/customers/${clientId}`);
    return data;
  },

  // POST /storage/upload expects one multipart part named "file"
  // (jpg, png, webp or pdf, at most 5 MB and 4096 x 4096 px).
  uploadPhoto: async (asset: PhotoAsset): Promise<ImageMetadata> => {
    const form = new FormData();
    if (Platform.OS === 'web') {
      const blob = await (await fetch(asset.uri)).blob();
      form.append('file', blob, asset.name);
      const { data } = await apiClient.post<ImageMetadata>('/storage/upload', form);
      return data;
    }
    form.append('file', { uri: asset.uri, name: asset.name, type: asset.mimeType } as any);
    const { data } = await apiClient.post<ImageMetadata>('/storage/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  // The upload endpoint knows nothing about jobs, so the stored file is linked
  // by recording it under checklists.photos on the job.
  uploadJobPhoto: async (jobId: string, asset: PhotoAsset): Promise<Job> => {
    const image = await api.uploadPhoto(asset);
    const job = await api.getJobDetail(jobId);
    return api.updateJob(jobId, {
      checklists: mergeChecklist(job.checklists, {
        photo: { id: image.id, file_name: image.file_name, uploaded_at: image.created_at },
      }),
    });
  },

  getPhotoUrl: async (fileId: string): Promise<string> => {
    const { data } = await apiClient.get<{ signed_url: string }>(`/storage/${fileId}/signed-url`);
    return data.signed_url;
  },

  analyzeSite: async (request: RiskAnalysisRequest): Promise<RiskAnalysis> => {
    const { data } = await apiClient.post<RiskAnalysis>('/ai/analyze', request, { timeout: 120000 });
    return data;
  },
};
