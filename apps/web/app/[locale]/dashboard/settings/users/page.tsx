"use client";

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslations } from 'next-intl';
import { apiClient } from '@/lib/api';
import { Mail, Shield, UserCheck, UserX, Users } from 'lucide-react';

export default function UserManagementPage() {
  const t = useTranslations('SettingsUsers');
  const queryClient = useQueryClient();
  const roleLabels: Record<string, string> = {
    Owner: t('role_owner'),
    Admin: t('role_admin'),
    Manager: t('role_manager'),
    Technician: t('role_technician'),
  };
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('Technician');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const { data: users = [], isLoading } = useQuery({
    queryKey: ['users'],
    queryFn: async () => {
      const res = await apiClient.get('/users');
      return res.data;
    }
  });

  const inviteMutation = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/users/invite', { email: inviteEmail, role: inviteRole });
      return res.data;
    },
    onSuccess: (data) => {
      setSuccess(t('invitation_ready', { link: data.link }));
      setInviteEmail('');
      setError('');
      queryClient.invalidateQueries({ queryKey: ['users'] });
    },
    onError: (err: any) => {
      setSuccess('');
      setError(err.response?.data?.detail || t('invite_failed'));
    }
  });

  const statusMutation = useMutation({
    mutationFn: async ({ userId, isActive }: {userId: string; isActive: boolean}) => {
      await apiClient.put(`/users/${userId}/status`, { is_active: isActive });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
    }
  });

  return (
    <div className="space-y-8 max-w-6xl pb-16">
      <div className="bg-card border border-border p-6 rounded-2xl">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Users className="w-5 h-5 text-emerald-400" /> {t('title')}
        </h2>
        <p className="text-sm text-gray-400 mt-2">{t('description')}</p>
      </div>

      <div className="grid md:grid-cols-3 gap-8">
        <div className="bg-card border border-border p-6 rounded-2xl space-y-4">
          <h3 className="font-bold text-white">{t('invite_title')}</h3>
          {error && <div className="text-red-400 text-sm bg-red-500/10 p-3 rounded-lg">{error}</div>}
          {success && <div className="text-emerald-400 text-sm bg-emerald-500/10 p-3 rounded-lg break-all">{success}</div>}
          <input type="email" value={inviteEmail} onChange={(event) => setInviteEmail(event.target.value)} placeholder="teammate@example.com" className="w-full px-4 py-3 rounded-xl bg-background border border-border text-sm text-white" />
          <select value={inviteRole} onChange={(event) => setInviteRole(event.target.value)} className="w-full px-4 py-3 rounded-xl bg-background border border-border text-sm text-white">
            <option value="Technician">{roleLabels.Technician}</option>
            <option value="Manager">{roleLabels.Manager}</option>
            <option value="Admin">{roleLabels.Admin}</option>
          </select>
          <button onClick={() => inviteMutation.mutate()} disabled={inviteMutation.isPending || !inviteEmail} className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all flex items-center justify-center gap-2 disabled:opacity-50">
            <Mail className="w-4 h-4" /> {t('send_invite')}
          </button>
        </div>

        <div className="md:col-span-2 bg-card border border-border rounded-2xl overflow-hidden">
          {isLoading ? (
            <div className="p-8 text-gray-500">{t('loading')}</div>
          ) : (
            <table className="w-full text-left text-sm text-gray-400">
              <thead className="bg-background/50 border-b border-border uppercase text-xs font-bold">
                <tr>
                  <th className="px-6 py-4">{t('column_user')}</th>
                  <th className="px-6 py-4">{t('column_role')}</th>
                  <th className="px-6 py-4">{t('column_status')}</th>
                  <th className="px-6 py-4 text-right">{t('column_action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {users.map((user: any) => (
                  <tr key={user.id} className="hover:bg-background/30 transition-colors">
                    <td className="px-6 py-4 font-medium text-white">{user.email}</td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                        <Shield className="w-3 h-3" /> {roleLabels[user.role] || user.role}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      {user.is_active ? (
                        <span className="text-emerald-400">{t('status_active')}</span>
                      ) : (
                        <span className="text-gray-400">{t('status_inactive')}</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right">
                      {user.is_active ? (
                        <button onClick={() => statusMutation.mutate({ userId: user.id, isActive: false })} className="text-red-400 hover:text-red-300 p-2 rounded-lg hover:bg-red-500/10 transition-colors">
                          <UserX className="w-5 h-5" />
                        </button>
                      ) : (
                        <button onClick={() => statusMutation.mutate({ userId: user.id, isActive: true })} className="text-emerald-400 hover:text-emerald-300 p-2 rounded-lg hover:bg-emerald-500/10 transition-colors">
                          <UserCheck className="w-5 h-5" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
