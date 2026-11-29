import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';
import AsyncStorage from '@react-native-async-storage/async-storage';

// The access token and tenant id live in the device keychain. The refresh token is
// never handled here: the backend keeps it in an HttpOnly cookie, which the native
// network layer stores and sends back on its own.
const ACCESS_TOKEN_KEY = 'arborai.access_token';
const TENANT_ID_KEY = 'arborai.tenant_id';

const useSecureStore = Platform.OS !== 'web';

async function setItem(key: string, value: string) {
  if (useSecureStore) await SecureStore.setItemAsync(key, value);
  else await AsyncStorage.setItem(key, value);
}

async function getItem(key: string): Promise<string | null> {
  return useSecureStore ? SecureStore.getItemAsync(key) : AsyncStorage.getItem(key);
}

async function removeItem(key: string) {
  if (useSecureStore) await SecureStore.deleteItemAsync(key);
  else await AsyncStorage.removeItem(key);
}

let cache: { accessToken: string | null; tenantId: string | null } | null = null;

async function load() {
  if (!cache) {
    cache = {
      accessToken: await getItem(ACCESS_TOKEN_KEY),
      tenantId: await getItem(TENANT_ID_KEY),
    };
  }
  return cache;
}

export const tokenStore = {
  getAccessToken: async () => (await load()).accessToken,
  getTenantId: async () => (await load()).tenantId,

  setAccessToken: async (accessToken: string) => {
    const current = await load();
    cache = { ...current, accessToken };
    await setItem(ACCESS_TOKEN_KEY, accessToken);
  },

  setSession: async (accessToken: string, tenantId: string | null) => {
    cache = { accessToken, tenantId };
    await setItem(ACCESS_TOKEN_KEY, accessToken);
    if (tenantId) await setItem(TENANT_ID_KEY, tenantId);
    else await removeItem(TENANT_ID_KEY);
  },

  clear: async () => {
    cache = { accessToken: null, tenantId: null };
    await removeItem(ACCESS_TOKEN_KEY);
    await removeItem(TENANT_ID_KEY);
  },
};
