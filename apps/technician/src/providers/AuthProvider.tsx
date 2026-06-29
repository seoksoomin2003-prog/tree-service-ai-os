import React, { createContext, useContext, useState, useEffect } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { User } from '../types';
import { api } from '../api/client';

interface AuthContextType {
  user: User | null;
  tenantId: string | null;
  token: string | null;
  login: (email: string, role: string, tenantId: string) => Promise<void>;
  logout: () => Promise<void>;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Restore auth state on mount
    const restoreAuth = async () => {
      try {
        const storedToken = await AsyncStorage.getItem('@jwt_token');
        const storedTenant = await AsyncStorage.getItem('@tenant_id');
        const storedUser = await AsyncStorage.getItem('@user_data');
        
        if (storedToken && storedTenant && storedUser) {
          setToken(storedToken);
          setTenantId(storedTenant);
          setUser(JSON.parse(storedUser));
        }
      } catch (e) {
        console.error('Failed to restore auth', e);
      } finally {
        setIsLoading(false);
      }
    };
    
    restoreAuth();
  }, []);

  const login = async (email: string, role: string, tenant: string) => {
    try {
      const data = await api.login(email, role, tenant);
      setToken(data.token);
      setTenantId(tenant);
      setUser(data.user as User);
      
      await AsyncStorage.setItem('@jwt_token', data.token);
      await AsyncStorage.setItem('@tenant_id', tenant);
      await AsyncStorage.setItem('@user_data', JSON.stringify(data.user));
    } catch (e) {
      throw e;
    }
  };

  const logout = async () => {
    setToken(null);
    setTenantId(null);
    setUser(null);
    await AsyncStorage.removeItem('@jwt_token');
    await AsyncStorage.removeItem('@tenant_id');
    await AsyncStorage.removeItem('@user_data');
  };

  return (
    <AuthContext.Provider value={{ user, tenantId, token, login, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
