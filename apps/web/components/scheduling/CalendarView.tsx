import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Clock, CheckCircle, Calendar, ArrowRight } from 'lucide-react';
import { useAuth } from '@/components/providers/Providers';
import { formatDate } from '@/lib/locale';
import { useTranslations } from 'next-intl';

export default function CalendarView() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const t = useTranslations('Calendar');
  const tenantLocale = user?.tenant?.locale || 'en-US';
  const tenantDateFormat = user?.tenant?.date_format || 'MM/DD/YYYY';
  const [draggedJob, setDraggedJob] = useState<string | null>(null);

  const { data: jobs = [], isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: async () => {
      const res = await apiClient.get('/jobs');
      return res.data;
    }
  });

  const updateJobStatus = useMutation({
    mutationFn: async ({ id, status, scheduled_at }: { id: string, status: string, scheduled_at?: string | null }) => {
      const payload: any = { status };
      if (scheduled_at !== undefined) payload.scheduled_at = scheduled_at;
      const res = await apiClient.put(`/jobs/${id}`, payload);
      return res.data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['jobs'] })
  });

  if (isLoading) return <div className="text-gray-400">{t('loading')}</div>;

  const unscheduled = jobs.filter((j: any) => !j.scheduled_at && j.status === 'scheduled');
  const scheduled = jobs.filter((j: any) => j.scheduled_at && j.status === 'scheduled');
  const inProgress = jobs.filter((j: any) => j.status === 'in_progress');
  const completed = jobs.filter((j: any) => j.status === 'completed');

  const handleDragStart = (e: React.DragEvent, jobId: string) => {
    e.dataTransfer.setData('jobId', jobId);
    setDraggedJob(jobId);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleDrop = (e: React.DragEvent, targetStatus: string, requireSchedule: boolean) => {
    e.preventDefault();
    const jobId = e.dataTransfer.getData('jobId');
    if (!jobId) return;
    
    setDraggedJob(null);

    const job = jobs.find((j: any) => j.id === jobId);
    if (!job) return;

    // Determine if we need to set or clear scheduled_at
    let newScheduledAt = job.scheduled_at;
    if (requireSchedule && !job.scheduled_at) {
      newScheduledAt = new Date().toISOString(); // Default to today
    } else if (!requireSchedule && targetStatus === 'scheduled') {
      newScheduledAt = null;
    }

    if (job.status !== targetStatus || job.scheduled_at !== newScheduledAt) {
      updateJobStatus.mutate({ id: jobId, status: targetStatus, scheduled_at: newScheduledAt });
    }
  };

  const JobCard = ({ job, showDate = false }: any) => (
    <div 
      draggable
      onDragStart={(e) => handleDragStart(e, job.id)}
      className={`bg-background border p-4 rounded-xl shadow-sm mb-3 cursor-grab active:cursor-grabbing transition-all ${draggedJob === job.id ? 'opacity-50 scale-95 border-emerald-500' : 'border-border hover:border-emerald-500/40'}`}
    >
      <h4 className="font-bold text-white mb-1">{job.title}</h4>
      <p className="text-xs text-gray-500 mb-2">📍 {job.location || t('no_location')}</p>
      
      {showDate && job.scheduled_at && (
        <div className="flex items-center gap-1 text-xs text-emerald-400 mb-3 bg-emerald-500/10 px-2 py-1 rounded w-max">
          <Calendar className="w-3 h-3" />
          {formatDate(job.scheduled_at, tenantLocale, tenantDateFormat)}
        </div>
      )}

      <div className="flex gap-2 mt-3">
        {job.status === 'scheduled' && (
          <button 
            onClick={() => updateJobStatus.mutate({ id: job.id, status: 'in_progress' })}
            className="flex items-center gap-1 text-xs px-3 py-1.5 bg-blue-500/10 text-blue-400 hover:bg-blue-500/20 rounded-lg transition-all w-full justify-center"
          >
            {t('start_job')} <ArrowRight className="w-3 h-3" />
          </button>
        )}
        {job.status === 'in_progress' && (
          <button 
            onClick={() => updateJobStatus.mutate({ id: job.id, status: 'completed' })}
            className="flex items-center gap-1 text-xs px-3 py-1.5 bg-emerald-500/10 text-emerald-400 hover:bg-emerald-500/20 rounded-lg transition-all w-full justify-center"
          >
            <CheckCircle className="w-3 h-3" /> {t('complete')}
          </button>
        )}
      </div>
    </div>
  );

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
      {/* Unscheduled */}
      <div 
        onDragOver={handleDragOver}
        onDrop={(e) => handleDrop(e, 'scheduled', false)}
        className={`bg-card border rounded-2xl p-4 flex flex-col h-[600px] transition-colors ${draggedJob ? 'border-dashed border-emerald-500/50 bg-emerald-500/5' : 'border-border'}`}
      >
        <h3 className="font-bold text-white mb-4 flex items-center gap-2">
          <Clock className="w-4 h-4 text-yellow-400" /> {t('column_unscheduled', { count: unscheduled.length })}
        </h3>
        <div className="flex-1 overflow-y-auto pr-2 pb-10">
          {unscheduled.map((job: any) => <JobCard key={job.id} job={job} />)}
        </div>
      </div>

      {/* Scheduled */}
      <div 
        onDragOver={handleDragOver}
        onDrop={(e) => handleDrop(e, 'scheduled', true)}
        className={`bg-card border rounded-2xl p-4 flex flex-col h-[600px] transition-colors ${draggedJob ? 'border-dashed border-emerald-500/50 bg-emerald-500/5' : 'border-border'}`}
      >
        <h3 className="font-bold text-white mb-4 flex items-center gap-2">
          <Calendar className="w-4 h-4 text-blue-400" /> {t('column_scheduled', { count: scheduled.length })}
        </h3>
        <div className="flex-1 overflow-y-auto pr-2 pb-10">
          {scheduled.map((job: any) => <JobCard key={job.id} job={job} showDate={true} />)}
        </div>
      </div>

      {/* In Progress */}
      <div 
        onDragOver={handleDragOver}
        onDrop={(e) => handleDrop(e, 'in_progress', true)}
        className={`bg-card border rounded-2xl p-4 flex flex-col h-[600px] transition-colors ${draggedJob ? 'border-dashed border-emerald-500/50 bg-emerald-500/5' : 'border-border'}`}
      >
        <h3 className="font-bold text-white mb-4 flex items-center gap-2">
          <Clock className="w-4 h-4 text-purple-400" /> {t('column_in_progress', { count: inProgress.length })}
        </h3>
        <div className="flex-1 overflow-y-auto pr-2 pb-10">
          {inProgress.map((job: any) => <JobCard key={job.id} job={job} showDate={true} />)}
        </div>
      </div>

      {/* Completed */}
      <div 
        onDragOver={handleDragOver}
        onDrop={(e) => handleDrop(e, 'completed', true)}
        className={`bg-card border rounded-2xl p-4 flex flex-col h-[600px] transition-colors ${draggedJob ? 'border-dashed border-emerald-500/50 bg-emerald-500/5' : 'border-border'}`}
      >
        <h3 className="font-bold text-white mb-4 flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-emerald-400" /> {t('column_completed', { count: completed.length })}
        </h3>
        <div className="flex-1 overflow-y-auto pr-2 pb-10 opacity-70">
          {completed.map((job: any) => <JobCard key={job.id} job={job} showDate={true} />)}
        </div>
      </div>
    </div>
  );
}
