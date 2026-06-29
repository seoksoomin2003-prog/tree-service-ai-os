import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { offlineQueue } from '../api/offlineQueue';
import NetInfo from '@react-native-community/netinfo';

export const useGetJobs = () => {
  return useQuery({
    queryKey: ['jobs'],
    queryFn: () => api.getJobs(),
  });
};

export const useJobDetail = (jobId: string) => {
  return useQuery({
    queryKey: ['job', jobId],
    queryFn: () => api.getJobDetail(jobId),
  });
};

export const useUpdateJobStatus = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ jobId, status }: { jobId: string; status: string }) => {
      const netInfo = await NetInfo.fetch();
      if (!netInfo.isConnected) {
        // Push to offline queue
        await offlineQueue.push({
          id: Math.random().toString(),
          url: `/jobs/${jobId}`,
          method: 'put',
          data: { status }
        });
        return { success: true, offline: true };
      }
      return api.updateJobStatus(jobId, status);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
    },
  });
};
