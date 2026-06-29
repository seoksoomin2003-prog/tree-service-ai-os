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
}

interface AuthContextType {
  user: User | null;
  tenantId: string | null;
  login: (email: string, password: string, redirectPath?: string) => Promise<void>;
  logout: () => void;
  refreshSession: (redirectPath?: string) => Promise<void>;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem('jwt_token');
    const tenant = localStorage.getItem('tenant_id');
    if (!token || !tenant) {
      setIsLoading(false);
      return;
    }

    refreshSession()
      .catch(() => {
        localStorage.removeItem('jwt_token');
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

  const persistSession = async (accessToken: string, tenantId: string, redirectPath?: string) => {
    localStorage.setItem('jwt_token', accessToken);
    localStorage.setItem('tenant_id', tenantId);

    const profile = await apiClient.get('/users/me', {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    const userData = {
      id: profile.data.id,
      email: profile.data.email,
      role: profile.data.role,
      name: profile.data.name,
      onboardingComplete: Boolean(profile.data.onboarding_complete),
    };

    localStorage.setItem('user_data', JSON.stringify(userData));
    setUser(userData);
    setTenantId(tenantId);
    pushWithOnboardingGuard(profile.data, redirectPath);
  };

  const refreshSession = async (redirectPath?: string) => {
    const token = localStorage.getItem('jwt_token');
    const tenant = localStorage.getItem('tenant_id');
    if (!token || !tenant) {
      setUser(null);
      setTenantId(null);
      return;
    }

    const profile = await apiClient.get('/users/me', {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    const userData = {
      id: profile.data.id,
      email: profile.data.email,
      role: profile.data.role,
      name: profile.data.name,
      onboardingComplete: Boolean(profile.data.onboarding_complete),
    };

    localStorage.setItem('user_data', JSON.stringify(userData));
    setUser(userData);
    setTenantId(tenant);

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

    await persistSession(res.data.access_token, res.data.tenant_id, redirectPath);
  };

  const logout = () => {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('tenant_id');
    localStorage.removeItem('user_data');
    setUser(null);
    setTenantId(null);
    router.push('/auth/login');
  };

  return (
    <AuthContext.Provider value={{ user, tenantId, login, logout, refreshSession, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        {children}
      </AuthProvider>
    </QueryClientProvider>
  );
}
