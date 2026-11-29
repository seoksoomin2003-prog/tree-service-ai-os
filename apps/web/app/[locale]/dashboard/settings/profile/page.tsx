"use client";

import React, { useEffect, useState } from 'react';
import { Laptop2, Mail, Trash2, User2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useTranslations } from 'next-intl';

import { apiClient } from '@/lib/api';
import { useAuth } from '@/components/providers/Providers';

export default function ProfileSettingsPage() {
  const t = useTranslations('SettingsProfile');
  const queryClient = useQueryClient();
  const { refreshSession } = useAuth();
  const [message, setMessage] = useState('');
  const [ownerName, setOwnerName] = useState('');
  const [businessEmail, setBusinessEmail] = useState('');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const { data: profile, isLoading } = useQuery({
    queryKey: ['profile'],
    queryFn: async () => {
      const res = await apiClient.get('/users/me');
      setOwnerName(res.data.name || '');
      setBusinessEmail(res.data.email || '');
      return res.data;
    },
  });

  const { data: sessions = [] } = useQuery({
    queryKey: ['sessions'],
    queryFn: async () => {
      const res = await apiClient.get('/users/me/sessions');
      return res.data;
    },
  });

  const updateProfile = useMutation({
    mutationFn: async () => apiClient.put('/users/me', { name: ownerName, email: businessEmail }),
    onSuccess: async () => {
      setMessage(t('profile_updated'));
      await queryClient.invalidateQueries({ queryKey: ['profile'] });
      await refreshSession();
    },
  });

  const updatePassword = useMutation({
    mutationFn: async () => apiClient.put('/users/me/password', { current_password: currentPassword, new_password: newPassword }),
    onSuccess: () => {
      setMessage(t('password_updated'));
      setCurrentPassword('');
      setNewPassword('');
    },
  });

  const revokeSession = useMutation({
    mutationFn: async (sessionId: string) => apiClient.delete(`/users/me/sessions/${sessionId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sessions'] }),
  });

  useEffect(() => {
    if (!message) return;
    const timeout = setTimeout(() => setMessage(''), 3000);
    return () => clearTimeout(timeout);
  }, [message]);

  if (isLoading) {
    return <div className="h-32 animate-pulse rounded-2xl border border-border bg-card" />;
  }

  return (
    <div className="max-w-4xl space-y-8 pb-16">
      {message && <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-300">{message}</div>}

      <div className="rounded-3xl border border-border bg-card p-6 space-y-5">
        <div>
          <h2 className="text-xl font-bold text-white">{t('owner_profile_title')}</h2>
          <p className="text-sm text-gray-400">{t('owner_profile_description')}</p>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <Field label={t('owner_name_label')} icon={<User2 className="h-4 w-4 text-gray-500" />}>
            <input value={ownerName} onChange={(e) => setOwnerName(e.target.value)} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
          </Field>
          <Field label={t('business_email_label')} icon={<Mail className="h-4 w-4 text-gray-500" />}>
            <input type="email" value={businessEmail} onChange={(e) => setBusinessEmail(e.target.value)} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
          </Field>
        </div>

        <button onClick={() => updateProfile.mutate()} disabled={updateProfile.isPending} className="rounded-2xl bg-emerald-500 px-6 py-3 text-sm font-extrabold text-black transition-all hover:bg-emerald-400 disabled:opacity-60">
          {updateProfile.isPending ? t('saving') : t('save_profile')}
        </button>
      </div>

      <div className="rounded-3xl border border-border bg-card p-6 space-y-5">
        <div>
          <h2 className="text-xl font-bold text-white">{t('password_title')}</h2>
          <p className="text-sm text-gray-400">{t('password_description')}</p>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <Field label={t('current_password_label')} icon={<User2 className="h-4 w-4 text-gray-500" />}>
            <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
          </Field>
          <Field label={t('new_password_label')} icon={<User2 className="h-4 w-4 text-gray-500" />}>
            <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
          </Field>
        </div>

        <button onClick={() => updatePassword.mutate()} disabled={updatePassword.isPending || !currentPassword || !newPassword} className="rounded-2xl border border-border bg-white/5 px-6 py-3 text-sm font-bold text-white transition-all hover:bg-white/10 disabled:opacity-60">
          {updatePassword.isPending ? t('updating') : t('update_password')}
        </button>
      </div>

      <div className="rounded-3xl border border-border bg-card p-6 space-y-4">
        <div>
          <h2 className="text-xl font-bold text-white">{t('sessions_title')}</h2>
          <p className="text-sm text-gray-400">{t('sessions_description')}</p>
        </div>

        {sessions.length ? sessions.map((session: any) => (
          <div key={session.id} className="flex items-center justify-between rounded-2xl border border-border bg-background p-4">
            <div className="flex items-center gap-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-blue-500/20 bg-blue-500/10 text-blue-400">
                <Laptop2 className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-bold text-white">{session.user_agent || profile?.email || t('current_session')}</p>
                <p className="text-xs text-gray-500">{t('session_details', { ip: session.ip_address ?? '', lastActive: session.last_active || t('current_session') })}</p>
              </div>
            </div>
            <button onClick={() => revokeSession.mutate(session.id)} className="rounded-xl p-2 text-gray-500 transition-colors hover:bg-red-500/10 hover:text-red-400">
              <Trash2 className="h-5 w-5" />
            </button>
          </div>
        )) : (
          <div className="text-sm text-gray-500">{t('no_sessions')}</div>
        )}
      </div>
    </div>
  );
}

function Field({ label, icon, children }: { label: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <label className="text-xs font-bold uppercase tracking-wider text-gray-400">{label}</label>
      <div className="flex items-center rounded-2xl border border-border bg-background px-4 focus-within:border-emerald-500/50">
        {icon}
        {children}
      </div>
    </div>
  );
}
