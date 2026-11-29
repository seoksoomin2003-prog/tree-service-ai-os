import React, { useEffect, useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { QueryClient } from '@tanstack/react-query';
import { PersistQueryClientProvider } from '@tanstack/react-query-persist-client';
import { createAsyncStoragePersister } from '@tanstack/query-async-storage-persister';
import AsyncStorage from '@react-native-async-storage/async-storage';
import NetInfo from '@react-native-community/netinfo';
import { onlineManager } from '@tanstack/react-query';
import AppNavigator from './src/navigation/AppNavigator';
import { offlineQueue } from './src/api/offlineQueue';
import { AuthProvider } from './src/providers/AuthProvider';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      gcTime: 1000 * 60 * 60 * 24, // 24 hours
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 2,
    },
    mutations: {
      retry: false,
    }
  },
});

const asyncStoragePersister = createAsyncStoragePersister({
  storage: AsyncStorage,
});

export default function App() {
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    // Pause queries while offline. NetInfo reports null until it has probed the
    // network, so only an explicit false counts as offline.
    return NetInfo.addEventListener((state) => {
      onlineManager.setOnline(state.isConnected !== false && state.isInternetReachable !== false);
    });
  }, []);

  useEffect(() => {
    // Changes queued offline have now reached the server: reload what is on screen.
    return offlineQueue.onFlushed(() => {
      queryClient.invalidateQueries();
    });
  }, []);

  return (
    <SafeAreaProvider>
      <StatusBar style="light" />
      <PersistQueryClientProvider
        client={queryClient}
        persistOptions={{ persister: asyncStoragePersister }}
        onSuccess={() => setIsReady(true)}
      >
        <AuthProvider>
          {isReady ? <AppNavigator /> : null}
        </AuthProvider>
      </PersistQueryClientProvider>
    </SafeAreaProvider>
  );
}
