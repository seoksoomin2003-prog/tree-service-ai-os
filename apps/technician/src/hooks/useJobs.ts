import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import NetInfo from '@react-native-community/netinfo';
import { api } from '../api/client';
import { offlineQueue } from '../api/offlineQueue';
import { Job, JobUpdate, PhotoAsset, RiskAnalysisRequest } from '../types';

async function isOffline() {
  return (await NetInfo.fetch()).isConnected === false;
}

export const useGetJobs = () =>
  useQuery({ queryKey: ['jobs'], queryFn: api.getJobs });

export const useJobDetail = (jobId: string) =>
  useQuery({ queryKey: ['job', jobId], queryFn: () => api.getJobDetail(jobId) });

export const useClient = (clientId: string | undefined) =>
  useQuery({
    queryKey: ['client', clientId],
    queryFn: () => api.getClient(clientId as string),
    enabled: Boolean(clientId),
    staleTime: 1000 * 60 * 30,
  });

type MutationResult = { offline: boolean };

export const useUpdateJob = () => {
  const queryClient = useQueryClient();

  return useMutation({
    networkMode: 'always',
    retry: false,
    mutationFn: async ({ jobId, update }: { jobId: string; update: JobUpdate }): Promise<MutationResult> => {
      if (await isOffline()) {
        await offlineQueue.push({ kind: 'job_update', jobId, update });
        // Show the change right away; the queue sends it once the device is back online.
        const patch = (job: Job): Job => ({ ...job, ...update } as Job);
        queryClient.setQueryData<Job>(['job', jobId], (job: Job | undefined) => (job ? patch(job) : job));
        queryClient.setQueryData<Job[]>(['jobs'], (jobs: Job[] | undefined) =>
          jobs?.map((job: Job) => (job.id === jobId ? patch(job) : job))
        );
        return { offline: true };
      }
      const job = await api.updateJob(jobId, update);
      queryClient.setQueryData(['job', jobId], job);
      return { offline: false };
    },
    onSuccess: (result) => {
      if (!result.offline) queryClient.invalidateQueries({ queryKey: ['jobs'] });
    },
  });
};

export const useUploadJobPhoto = () => {
  const queryClient = useQueryClient();

  return useMutation({
    networkMode: 'always',
    retry: false,
    mutationFn: async ({ jobId, asset }: { jobId: string; asset: PhotoAsset }): Promise<MutationResult> => {
      if (await isOffline()) {
        await offlineQueue.push({ kind: 'job_photo', jobId, asset });
        return { offline: true };
      }
      const job = await api.uploadJobPhoto(jobId, asset);
      queryClient.setQueryData(['job', jobId], job);
      return { offline: false };
    },
  });
};

export const useAnalyzeSite = () =>
  useMutation({
    retry: false,
    mutationFn: (request: RiskAnalysisRequest) => api.analyzeSite(request),
  });
