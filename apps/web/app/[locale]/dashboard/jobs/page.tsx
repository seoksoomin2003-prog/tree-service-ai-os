"use client";

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { useTranslations } from 'next-intl';

import CalendarView from '@/components/scheduling/CalendarView';

// Statuses are free text in the API; older rows use "Completed" / "In Progress".
const normalizeStatus = (status?: string | null) =>
  (status || '').trim().toLowerCase().replace(/[\s-]+/g, '_');

export default function JobsPage() {
  const queryClient = useQueryClient();
  const t = useTranslations('Jobs');
  const [title, setTitle] = useState('');
  const [client, setClient] = useState('');
  const [location, setLocation] = useState('');
  const [view, setView] = useState<'list' | 'calendar'>('list');

  const { data: jobs, isLoading, isError } = useQuery({
    queryKey: ['jobs'],
    queryFn: () => apiClient.get('/jobs').then(res => res.data)
  });

  const createJob = useMutation({
    mutationFn: (newJob: any) => apiClient.post('/jobs', newJob),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      setTitle('');
      setClient('');
      setLocation('');
    }
  });

  const jobStatusLabels: Record<string, string> = {
    completed: t('complete'),
    in_progress: t('in_progress'),
    scheduled: t('pending'),
    pending: t('pending')
  };

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title) return;
    
    createJob.mutate({ title, client_id: client || "00000000-0000-0000-0000-000000000000", location, status: 'scheduled' });
  };

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-black tracking-tight">{t('active_dispatches')}</h1>
          <p className="text-gray-400">{t('subtitle')}</p>
        </div>
        <div className="flex gap-2 p-1 bg-card rounded-lg border border-border">
          <button 
            onClick={() => setView('list')} 
            className={`px-4 py-2 rounded-md text-sm font-bold cursor-pointer ${view === 'list' ? 'bg-emerald-500/20 text-emerald-400' : 'text-gray-400 hover:text-white'}`}
          >
            {t('view_list')}
          </button>
          <button 
            onClick={() => setView('calendar')} 
            className={`px-4 py-2 rounded-md text-sm font-bold cursor-pointer ${view === 'calendar' ? 'bg-emerald-500/20 text-emerald-400' : 'text-gray-400 hover:text-white'}`}
          >
            {t('view_calendar')}
          </button>
        </div>
      </div>

      {view === 'calendar' ? (
        <CalendarView />
      ) : (
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Jobs list */}
          <div className="lg:col-span-2 space-y-4">
            {isLoading ? (
               <div className="p-6 rounded-2xl bg-card border border-border h-32 flex items-center justify-center animate-pulse">{t('loading')}</div>
            ) : isError ? (
               <div className="p-6 rounded-2xl bg-red-500/10 border border-red-500/30 text-red-400">{t('load_error')}</div>
            ) : jobs?.length === 0 ? (
               <div className="p-6 rounded-2xl bg-card border border-border text-gray-500 text-center">{t('no_jobs')}</div>
            ) : (
              jobs?.map((job: any) => (
                <div key={job.id} className="p-6 rounded-2xl bg-card border border-border flex flex-col md:flex-row justify-between items-start md:items-center gap-4 transition-all hover:border-emerald-500/40">
                  <div>
                    <h3 className="font-bold text-lg">{job.title}</h3>
                    <p className="text-sm text-gray-400 mt-1">{t('client_id_value', { id: job.client_id ?? '' })}</p>
                    <p className="text-xs text-gray-500 mt-2">📍 {job.location || t('location_pending')}</p>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-semibold uppercase ${
                    normalizeStatus(job.status) === 'completed' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                    normalizeStatus(job.status) === 'in_progress' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                    'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                  }`}>
                    {jobStatusLabels[normalizeStatus(job.status)] ?? job.status ?? t('pending')}
                  </span>
                </div>
              ))
            )}
          </div>

          {/* Dispatch Form */}
          <div className="p-6 rounded-2xl bg-card border border-border h-fit">
            <h3 className="font-bold text-lg mb-4">{t('create_dispatch')}</h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('job_title')}</label>
                <input 
                  type="text" 
                  placeholder={t('job_title_placeholder')}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                />
              </div>
              <div>
                <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('client_id')}</label>
                <input 
                  type="text" 
                  placeholder={t('client_id_placeholder')}
                  value={client}
                  onChange={(e) => setClient(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                />
              </div>
              <div>
                <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('location')}</label>
                <input 
                  type="text" 
                  placeholder={t('location_placeholder')}
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                />
              </div>
              <button 
                type="submit" 
                disabled={createJob.isPending}
                className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all text-sm shadow-lg shadow-emerald-500/20 disabled:opacity-50 cursor-pointer"
              >
                {createJob.isPending ? t('scheduling') : t('schedule_crew')}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
