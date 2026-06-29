import AsyncStorage from '@react-native-async-storage/async-storage';
import NetInfo from '@react-native-community/netinfo';
import { apiClient } from './client';

const QUEUE_KEY = '@offline_mutation_queue';

interface QueuedMutation {
  id: string;
  url: string;
  method: 'post' | 'put' | 'delete';
  data?: any;
  headers?: any;
}

export const offlineQueue = {
  push: async (mutation: QueuedMutation) => {
    const currentQueue = await offlineQueue.get();
    currentQueue.push(mutation);
    await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(currentQueue));
  },

  get: async (): Promise<QueuedMutation[]> => {
    const queueData = await AsyncStorage.getItem(QUEUE_KEY);
    return queueData ? JSON.parse(queueData) : [];
  },

  clear: async () => {
    await AsyncStorage.removeItem(QUEUE_KEY);
  },

  flush: async () => {
    const netInfo = await NetInfo.fetch();
    if (!netInfo.isConnected) return;

    const queue = await offlineQueue.get();
    if (queue.length === 0) return;

    const remainingQueue: QueuedMutation[] = [];

    for (const mutation of queue) {
      try {
        await apiClient({
          url: mutation.url,
          method: mutation.method,
          data: mutation.data,
          headers: mutation.headers,
        });
      } catch (error) {
        console.error('Failed to flush mutation', mutation.id, error);
        // If it fails due to network, keep it in queue. If it's a 4xx error, drop it to prevent infinite loop.
        if (error.response && error.response.status >= 400 && error.response.status < 500) {
          // Drop it
        } else {
          remainingQueue.push(mutation);
        }
      }
    }

    await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(remainingQueue));
  }
};

// Setup network listener to auto-flush when coming back online
NetInfo.addEventListener(state => {
  if (state.isConnected) {
    offlineQueue.flush();
  }
});
