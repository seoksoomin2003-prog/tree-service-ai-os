import AsyncStorage from '@react-native-async-storage/async-storage';
import NetInfo from '@react-native-community/netinfo';
import axios from 'axios';
import { api } from './client';
import { tokenStore } from './tokenStore';
import { JobUpdate, PhotoAsset } from '../types';

const QUEUE_KEY = '@offline_mutation_queue';

export type QueuedMutation =
  | { id: string; kind: 'job_update'; jobId: string; update: JobUpdate }
  | { id: string; kind: 'job_photo'; jobId: string; asset: PhotoAsset };

type NewMutation =
  | { kind: 'job_update'; jobId: string; update: JobUpdate }
  | { kind: 'job_photo'; jobId: string; asset: PhotoAsset };

let flushing: Promise<void> | null = null;
const listeners = new Set<() => void>();

async function read(): Promise<QueuedMutation[]> {
  const raw = await AsyncStorage.getItem(QUEUE_KEY);
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw);
    // Entries written by older builds had no `kind`; they cannot be replayed.
    return Array.isArray(parsed) ? parsed.filter((m) => m && m.kind) : [];
  } catch {
    return [];
  }
}

async function run(mutation: QueuedMutation) {
  if (mutation.kind === 'job_update') {
    await api.updateJob(mutation.jobId, mutation.update);
  } else {
    await api.uploadJobPhoto(mutation.jobId, mutation.asset);
  }
}

async function flushOnce() {
  const netInfo = await NetInfo.fetch();
  if (netInfo.isConnected === false) return;
  if (!(await tokenStore.getAccessToken())) return;

  const queue = await read();
  if (queue.length === 0) return;

  const done = new Set<string>();
  for (const mutation of queue) {
    try {
      await run(mutation);
      done.add(mutation.id);
    } catch (error) {
      const status = axios.isAxiosError(error) ? error.response?.status : undefined;
      if (status === 401 || status === 429 || status === undefined || status >= 500) {
        // Signed out, rate limited, offline or server trouble: keep it and stop for now.
        break;
      }
      // Any other 4xx will never succeed, so drop it instead of retrying forever.
      console.warn('Dropping queued change rejected by the server', mutation.kind, status);
      done.add(mutation.id);
    }
  }

  // Re-read so that changes queued while flushing are not lost.
  const latest = await read();
  await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(latest.filter((m) => !done.has(m.id))));
  if (done.size > 0) listeners.forEach((listener) => listener());
}

export const offlineQueue = {
  push: async (mutation: NewMutation) => {
    const queue = await read();
    queue.push({ ...mutation, id: `${Date.now()}-${Math.random().toString(36).slice(2)}` });
    await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(queue));
  },

  get: read,

  clear: async () => {
    await AsyncStorage.removeItem(QUEUE_KEY);
  },

  flush: (): Promise<void> => {
    if (!flushing) {
      flushing = flushOnce()
        .catch((error) => console.warn('Offline queue flush failed', error))
        .finally(() => {
          flushing = null;
        });
    }
    return flushing;
  },

  // Called after queued changes reach the server, so screens can refetch.
  onFlushed: (listener: () => void) => {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
};

NetInfo.addEventListener((state) => {
  if (state.isConnected) offlineQueue.flush();
});
