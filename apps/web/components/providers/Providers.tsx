"use client";

import React, { createContext, useContext, useState, useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useRouter } from '@/i18n/routing';
import { apiClient } from '@/lib/api';

const queryClient = new QueryClient();

interface User {
  id: string;
  email: string;
  role: string;
  name?: string | null;
  onboardingComplete: boolean;
  tenant?: any;
}

interface AuthContextType {
  user: User | null;
  tenantId: string | null;
  login: (email: string, password: string, redirectPath?: string) => Promise<{ status: string; mfaToken?: string }>;
  logout: () => void;
  refreshSession: (redirectPath?: string) => Promise<void>;
  verifyMfaLogin: (mfaToken: string, code: string, redirectPath?: string) => Promise<void>;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const tenant = localStorage.getItem('tenant_id');
    refreshSession()
      .catch(() => {
        localStorage.removeItem('tenant_id');
        localStorage.removeItem('user_data');
        setUser(null);
        setTenantId(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const pushWithOnboardingGuard = (profile: any, redirectPath?: string) => {
    const nextPath = redirectPath || (profile.onboarding_complete ? '/dashboard' : '/onboarding');
    router.push(nextPath);
  };

  const persistSession = async (tenantId: string, redirectPath?: string) => {
    localStorage.setItem('tenant_id', tenantId);

    const profile = await apiClient.get('/users/me');

    const userData = {
      id: profile.data.id,
      email: profile.data.email,
      role: profile.data.role,
      name: profile.data.name,
      onboardingComplete: Boolean(profile.data.onboarding_complete),
      tenant: profile.data.tenant,
    };

    localStorage.setItem('user_data', JSON.stringify(userData));
    setUser(userData);
    setTenantId(tenantId);
    pushWithOnboardingGuard(profile.data, redirectPath);
  };

  const refreshSession = async (redirectPath?: string) => {
    const tenant = localStorage.getItem('tenant_id');

    // Call refresh API first to rotate tokens and verify cookie session
    try {
      await apiClient.post('/refresh');
    } catch (e) {
      setUser(null);
      setTenantId(null);
      return;
    }

    const profile = await apiClient.get('/users/me');

    const userData = {
      id: profile.data.id,
      email: profile.data.email,
      role: profile.data.role,
      name: profile.data.name,
      onboardingComplete: Boolean(profile.data.onboarding_complete),
      tenant: profile.data.tenant,
    };

    localStorage.setItem('user_data', JSON.stringify(userData));
    setUser(userData);
    setTenantId(tenant || profile.data.tenant_id);

    if (redirectPath) {
      pushWithOnboardingGuard(profile.data, redirectPath);
    }
  };

  const login = async (email: string, password: string, redirectPath?: string) => {
    const formData = new FormData();
    formData.append('username', email);
    formData.append('password', password);

    const res = await apiClient.post('/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });

    if (res.data.status === 'mfa_required') {
      return { status: 'mfa_required', mfaToken: res.data.mfa_token };
    }

    await persistSession(res.data.tenant_id, redirectPath);
    return { status: 'success' };
  };

  const verifyMfaLogin = async (mfaToken: string, code: string, redirectPath?: string) => {
    const res = await apiClient.post('/login/mfa', { mfa_token: mfaToken, code });
    await persistSession(res.data.tenant_id, redirectPath);
  };

  const logout = async () => {
    try {
      await apiClient.post('/logout');
    } catch (e) {
      // Ignore
    }
    localStorage.removeItem('tenant_id');
    localStorage.removeItem('user_data');
    setUser(null);
    setTenantId(null);
    router.push('/auth/login');
  };

  return (
    <AuthContext.Provider value={{ user, tenantId, login, logout, refreshSession, verifyMfaLogin, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);

import { LocaleProvider } from './LocaleProvider';

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <LocaleProvider>
          {children}
        </LocaleProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}
