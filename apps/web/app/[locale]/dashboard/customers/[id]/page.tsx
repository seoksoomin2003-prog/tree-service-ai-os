"use client";

import React, { useState } from 'react';
import { useParams } from 'next/navigation';
import { useRouter, Link } from '@/i18n/routing';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { UserCircle, Mail, Phone, MapPin, FileText, Calendar, Trash2, Edit, Plus } from 'lucide-react';
import { formatCurrency, formatDateTime } from '@/lib/locale';
import { useLocaleSettings } from '@/components/providers/LocaleProvider';
import { useTranslations } from 'next-intl';

export default function CustomerDetailPage() {
  const { id } = useParams<{id: string}>();
  const { locale: tenantLocale, currency: tenantCurrency, dateFormat: tenantDateFormat, timeFormat: tenantTimeFormat } = useLocaleSettings();
  const router = useRouter();
  const t = useTranslations('CustomerDetail');
  const jobStatusLabels: Record<string, string> = {
    scheduled: t('job_status_scheduled'),
    pending: t('job_status_pending'),
    in_progress: t('job_status_in_progress'),
    completed: t('job_status_completed'),
    cancelled: t('job_status_cancelled'),
    canceled: t('job_status_cancelled')
  };
  const quoteStatusLabels: Record<string, string> = {
    draft: t('quote_status_draft'),
    pending: t('quote_status_pending'),
    approved: t('quote_status_approved'),
    rejected: t('quote_status_rejected')
  };
  const queryClient = useQueryClient();
  const [newNote, setNewNote] = useState('');
  const [editForm, setEditForm] = useState({
    name: '',
    email: '',
    phone: '',
    address: ''
  });
  const [isEditing, setIsEditing] = useState(false);

  const { data: customer, isLoading } = useQuery({
    queryKey: ['customer', id],
    queryFn: async () => {
      const res = await apiClient.get(`/customers/${id}/details`);
      return res.data;
    },
    enabled: Boolean(id)
  });

  const saveNote = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post(`/customers/${id}/notes`, { note: newNote });
      return res.data;
    },
    onSuccess: () => {
      setNewNote('');
      queryClient.invalidateQueries({ queryKey: ['customer', id] });
    }
  });

  const updateCustomer = useMutation({
    mutationFn: async () => {
      const res = await apiClient.put(`/customers/${id}`, editForm);
      return res.data;
    },
    onSuccess: () => {
      setIsEditing(false);
      queryClient.invalidateQueries({ queryKey: ['customer', id] });
      queryClient.invalidateQueries({ queryKey: ['customers'] });
    }
  });

  const deleteCustomer = useMutation({
    mutationFn: async () => {
      await apiClient.delete(`/customers/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers'] });
      router.push('/dashboard/customers');
    }
  });

  const openEdit = () => {
    if (!customer) {
      return;
    }

    setEditForm({
      name: customer.name || '',
      email: customer.email || '',
      phone: customer.phone || '',
      address: customer.address || ''
    });
    setIsEditing(true);
  };

  if (isLoading) {
    return <div className="animate-pulse h-64 bg-card rounded-xl border border-border mt-8" />;
  }

  if (!customer) {
    return <div className="mt-8 text-center text-gray-500">{t('not_found')}</div>;
  }

  return (
    <div className="space-y-8 pb-16">
      <div className="bg-card border border-border rounded-2xl p-6 md:p-8 flex flex-col md:flex-row gap-6 items-start md:items-center justify-between">
        <div className="flex items-center gap-6">
          <div className="w-20 h-20 bg-emerald-500/10 border-2 border-emerald-500/20 rounded-full flex items-center justify-center">
            <UserCircle className="w-10 h-10 text-emerald-400" />
          </div>
          <div>
            <h1 className="text-3xl font-black text-white">{customer.name}</h1>
            <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-400">
              {customer.email && <span className="flex items-center gap-1"><Mail className="w-4 h-4" /> {customer.email}</span>}
              {customer.phone && <span className="flex items-center gap-1"><Phone className="w-4 h-4" /> {customer.phone}</span>}
              {customer.address && <span className="flex items-center gap-1"><MapPin className="w-4 h-4" /> {customer.address}</span>}
            </div>
          </div>
        </div>

        <div className="flex gap-3">
          <button
            onClick={openEdit}
            className="px-4 py-2 bg-white/5 hover:bg-white/10 text-white font-bold rounded-xl transition-all border border-border flex items-center gap-2"
          >
            <Edit className="w-4 h-4" /> {t('edit')}
          </button>
          <button
            onClick={() => deleteCustomer.mutate()}
            className="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 font-bold rounded-xl transition-all border border-red-500/20 flex items-center gap-2"
          >
            <Trash2 className="w-4 h-4" /> {t('delete')}
          </button>
        </div>
      </div>

      {isEditing && (
        <div className="bg-card border border-border rounded-2xl p-6 space-y-4">
          <h2 className="text-xl font-bold text-white">{t('edit_title')}</h2>
          <div className="grid md:grid-cols-2 gap-4">
            <input
              value={editForm.name}
              onChange={(event) => setEditForm((current) => ({ ...current, name: event.target.value }))}
              placeholder={t('name_placeholder')}
              className="px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
            />
            <input
              value={editForm.email}
              onChange={(event) => setEditForm((current) => ({ ...current, email: event.target.value }))}
              placeholder={t('email_placeholder')}
              className="px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
            />
            <input
              value={editForm.phone}
              onChange={(event) => setEditForm((current) => ({ ...current, phone: event.target.value }))}
              placeholder={t('phone_placeholder')}
              className="px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
            />
            <input
              value={editForm.address}
              onChange={(event) => setEditForm((current) => ({ ...current, address: event.target.value }))}
              placeholder={t('address_placeholder')}
              className="px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
            />
          </div>
          <div className="flex gap-3">
            <button
              onClick={() => updateCustomer.mutate()}
              disabled={updateCustomer.isPending}
              className="px-5 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50"
            >
              {t('save')}
            </button>
            <button
              onClick={() => setIsEditing(false)}
              className="px-5 py-3 bg-white/5 hover:bg-white/10 text-white font-bold rounded-xl transition-all border border-border"
            >
              {t('cancel')}
            </button>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-8">
          <div className="bg-card border border-border rounded-2xl p-6">
            <h2 className="font-bold text-white mb-4 flex items-center gap-2">
              <Calendar className="w-5 h-5 text-emerald-400" /> {t('jobs_title')}
            </h2>
            {customer.jobs?.length ? (
              <div className="space-y-3">
                {customer.jobs.map((job: any) => (
                  <div key={job.id} className="p-4 rounded-xl bg-background border border-border flex items-center justify-between gap-4">
                    <div>
                      <p className="font-bold text-white">{job.title}</p>
                      <p className="text-xs text-gray-500">{job.location || t('no_location')}</p>
                    </div>
                    <span className="px-3 py-1 rounded-full text-xs font-semibold uppercase bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                      {jobStatusLabels[job.status] ?? job.status}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">{t('no_jobs')}</p>
            )}
          </div>

          <div className="bg-card border border-border rounded-2xl p-6">
            <h2 className="font-bold text-white mb-4 flex items-center gap-2">
              <FileText className="w-5 h-5 text-blue-400" /> {t('quotes_title')}
            </h2>
            {customer.quotes?.length ? (
              <div className="space-y-3">
                {customer.quotes.map((quote: any) => (
                  <div key={quote.id} className="p-4 rounded-xl bg-background border border-border flex items-center justify-between gap-4">
                    <div>
                      <p className="font-bold text-white">{t('quote_number', { id: quote.id.substring(0, 8) })}</p>
                      <p className="text-xs text-gray-500">{t('quote_total', { amount: formatCurrency(quote.total_estimated, tenantLocale, tenantCurrency) })}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      {quote.pdf_url && (
                        <a href={quote.pdf_url} target="_blank" rel="noreferrer" className="text-sm text-emerald-400 hover:underline">
                          PDF
                        </a>
                      )}
                      <span className="px-3 py-1 rounded-full text-xs font-semibold uppercase bg-blue-500/10 text-blue-400 border border-blue-500/20">
                        {quoteStatusLabels[quote.status] ?? quote.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">{t('no_quotes')}</p>
            )}
          </div>
        </div>

        <div className="space-y-8">
          <div className="bg-card border border-border rounded-2xl p-6">
            <h2 className="font-bold text-white mb-4">{t('quick_actions')}</h2>
            <div className="space-y-2">
              <Link href="/dashboard/customers" className="w-full flex items-center gap-3 p-3 text-sm text-gray-300 hover:text-white hover:bg-white/5 rounded-lg transition-colors">
                <UserCircle className="w-5 h-5 text-emerald-400" /> {t('back_to_customers')}
              </Link>
              <Link href="/dashboard/jobs" className="w-full flex items-center gap-3 p-3 text-sm text-gray-300 hover:text-white hover:bg-white/5 rounded-lg transition-colors">
                <Plus className="w-5 h-5 text-blue-400" /> {t('create_job')}
              </Link>
            </div>
          </div>

          <div className="bg-card border border-border rounded-2xl p-6 space-y-4">
            <h2 className="font-bold text-white">{t('notes_title')}</h2>
            <div className="flex gap-3">
              <input
                value={newNote}
                onChange={(event) => setNewNote(event.target.value)}
                placeholder={t('note_placeholder')}
                className="flex-1 px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
              />
              <button
                onClick={() => saveNote.mutate()}
                disabled={saveNote.isPending || !newNote.trim()}
                className="px-4 py-3 bg-yellow-500 hover:bg-yellow-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50"
              >
                {t('save')}
              </button>
            </div>

            {customer.notes?.length ? (
              <div className="space-y-3">
                {customer.notes.map((note: any) => (
                  <div key={note.id} className="p-4 rounded-xl bg-background border border-border">
                    <p className="text-sm text-white">{note.note}</p>
                    <p className="text-xs text-gray-500 mt-2">{formatDateTime(note.created_at, tenantLocale, tenantDateFormat, tenantTimeFormat)}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">{t('no_notes')}</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
