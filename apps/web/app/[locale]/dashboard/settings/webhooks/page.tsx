"use client";

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslations } from 'next-intl';
import { apiClient } from '@/lib/api';
import { Plus, Trash2, Webhook } from 'lucide-react';

export default function WebhooksPage() {
  const t = useTranslations('SettingsWebhooks');
  const queryClient = useQueryClient();
  const [url, setUrl] = useState('');
  const [events, setEvents] = useState<string[]>([]);

  const availableEvents = ['job.created', 'job.completed', 'quote.created', 'quote.approved', 'customer.created', 'invoice.paid'];

  const { data: webhooks = [], isLoading } = useQuery({
    queryKey: ['webhooks'],
    queryFn: async () => {
      const res = await apiClient.get('/settings/webhooks');
      return res.data;
    }
  });

  const createWebhook = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/settings/webhooks', { url, events });
      return res.data;
    },
    onSuccess: () => {
      setUrl('');
      setEvents([]);
      queryClient.invalidateQueries({ queryKey: ['webhooks'] });
    }
  });

  const deleteWebhook = useMutation({
    mutationFn: async (hookId: string) => {
      await apiClient.delete(`/settings/webhooks/${hookId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['webhooks'] });
    }
  });

  const toggleEvent = (eventName: string) => {
    setEvents((current) => current.includes(eventName) ? current.filter((item) => item !== eventName) : [...current, eventName]);
  };

  return (
    <div className="space-y-8 max-w-5xl pb-16">
      <div className="bg-card border border-border p-6 rounded-2xl">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Webhook className="w-5 h-5 text-indigo-400" /> {t('title')}
        </h2>
        <p className="text-sm text-gray-400 mt-2">{t('description')}</p>
      </div>

      <div className="bg-card border border-border p-6 rounded-2xl space-y-4">
        <h3 className="font-bold text-white">{t('create_title')}</h3>
        <input value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://example.com/webhooks/arborai" className="w-full px-4 py-3 rounded-xl bg-background border border-border text-sm text-white" />
        <div className="grid sm:grid-cols-2 gap-3">
          {availableEvents.map((eventName) => (
            <label key={eventName} className="flex items-center gap-3 p-3 rounded-lg border border-border cursor-pointer hover:bg-white/5">
              <input type="checkbox" checked={events.includes(eventName)} onChange={() => toggleEvent(eventName)} />
              <span className="text-sm font-mono text-gray-300">{eventName}</span>
            </label>
          ))}
        </div>
        <button onClick={() => createWebhook.mutate()} disabled={createWebhook.isPending || !url || events.length === 0} className="px-6 py-3 bg-indigo-500 hover:bg-indigo-600 text-white font-extrabold rounded-xl transition-all flex items-center gap-2 disabled:opacity-50">
          <Plus className="w-4 h-4" /> {t('add_webhook')}
        </button>
      </div>

      <div className="bg-card border border-border rounded-2xl overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-gray-500">{t('loading')}</div>
        ) : webhooks.length === 0 ? (
          <div className="p-8 text-center text-gray-500">{t('empty')}</div>
        ) : (
          <div className="divide-y divide-border">
            {webhooks.map((hook: any) => (
              <div key={hook.id} className="p-6 flex items-start justify-between gap-4">
                <div>
                  <p className="font-mono text-white">{hook.url}</p>
                  <div className="flex gap-2 flex-wrap mt-3">
                    {hook.events.map((eventName: string) => (
                      <span key={eventName} className="px-2 py-1 bg-white/10 rounded-md text-xs font-bold text-gray-300">{eventName}</span>
                    ))}
                  </div>
                </div>
                <button onClick={() => deleteWebhook.mutate(hook.id)} className="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 rounded-xl border border-red-500/20 transition-all flex items-center gap-2">
                  <Trash2 className="w-4 h-4" /> {t('delete')}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
