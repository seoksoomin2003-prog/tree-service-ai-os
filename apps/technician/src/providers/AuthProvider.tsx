import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useQueryClient } from '@tanstack/react-query';
import { User } from '../types';
import { api, LoginResult, setSessionExpiredHandler } from '../api/client';
import { offlineQueue } from '../api/offlineQueue';
import { tokenStore } from '../api/tokenStore';

const USER_KEY = '@user_data';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<LoginResult>;
  verifyMfa: (mfaToken: string, code: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const signIn = useCallback(async (nextUser: User) => {
    await AsyncStorage.setItem(USER_KEY, JSON.stringify(nextUser));
    setUser(nextUser);
    offlineQueue.flush();
  }, []);

  // Cached jobs belong to the signed-in workspace, so they go when the session does.
  const clearLocalSession = useCallback(async () => {
    setUser(null);
    queryClient.clear();
    await AsyncStorage.removeItem(USER_KEY);
  }, [queryClient]);

  useEffect(() => {
    const restore = async () => {
      try {
        const [token, storedUser] = await Promise.all([
          tokenStore.getAccessToken(),
          AsyncStorage.getItem(USER_KEY),
        ]);
        if (token && storedUser) setUser(JSON.parse(storedUser));
      } catch (e) {
        console.error('Failed to restore auth', e);
      } finally {
        setIsLoading(false);
      }
    };
    restore();
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => {
      clearLocalSession();
    });
    return () => setSessionExpiredHandler(null);
  }, [clearLocalSession]);

  const login = useCallback(
    async (email: string, password: string) => {
      const result = await api.login(email, password);
      if (result.status === 'ok') await signIn(result.user);
      return result;
    },
    [signIn]
  );

  const verifyMfa = useCallback(
    async (mfaToken: string, code: string) => {
      await signIn(await api.verifyMfa(mfaToken, code));
    },
    [signIn]
  );

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // Offline: the server session ends when its refresh token expires.
    }
    await offlineQueue.clear();
    await clearLocalSession();
  }, [clearLocalSession]);

  return (
    <AuthContext.Provider value={{ user, isLoading, login, verifyMfa, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
