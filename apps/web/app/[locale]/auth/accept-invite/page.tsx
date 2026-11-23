"use client";

import React, { useState, useEffect } from 'react';
import { Link } from '@/i18n/routing';
import { useSearchParams } from 'next/navigation';
import { useRouter } from '@/i18n/routing';
import { useMutation } from '@tanstack/react-query';
import axios from 'axios';
import { UserPlus, ArrowRight } from 'lucide-react';
import { useAuth } from '@/components/providers/Providers';
import { useTranslations } from 'next-intl';

function AcceptInviteForm() {
  const t = useTranslations('AuthPages.accept_invite');
  const searchParams = useSearchParams();
  const router = useRouter();
  const { refreshSession } = useAuth();
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  
  const token = searchParams?.get('token');

  useEffect(() => {
    if (!token) {
      setError(t('invalid_token'));
    }
  }, [token, t]);

  const acceptMutation = useMutation({
    mutationFn: async () => {
      const res = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/users/accept-invite`, {
        token,
        password
      }, {
        withCredentials: true
      });
      return res.data;
    },
    onSuccess: async (data) => {
      setSuccess(true);
      setError('');
      if (data.tenant_id) {
        localStorage.setItem('tenant_id', data.tenant_id);
        await refreshSession('/dashboard');
      }
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || t('failed'));
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    if (password !== confirmPassword) {
      setError(t('no_match'));
      return;
    }
    acceptMutation.mutate();
  };

  return (
    <div className="w-full max-w-md p-8 rounded-2xl bg-card border border-border shadow-2xl space-y-6">
      <div className="text-center space-y-2">
        <div className="mx-auto w-12 h-12 rounded-full bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 mb-4">
          <UserPlus className="w-6 h-6" />
        </div>
        <h1 className="text-3xl font-black text-white">{t('title')}</h1>
        <p className="text-sm text-gray-400">{t('subtitle')}</p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm text-center">
          {error}
        </div>
      )}

      {success ? (
        <div className="space-y-6 text-center">
          <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm font-bold">
            {t('success')}
          </div>
          <button 
            onClick={() => router.push('/auth/login')}
            className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all text-sm shadow-lg flex items-center justify-center gap-2"
          >
            {t('proceed')} <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('create_password')}</label>
            <input 
              type="password" 
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 outline-none text-sm"
              placeholder="••••••••"
              disabled={!token}
            />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('confirm_password')}</label>
            <input 
              type="password" 
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 outline-none text-sm"
              placeholder="••••••••"
              disabled={!token}
            />
          </div>

          <button 
            type="submit" 
            disabled={acceptMutation.isPending || !token}
            className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all text-sm shadow-lg shadow-emerald-500/20 disabled:opacity-50"
          >
            {acceptMutation.isPending ? t('activating') : t('activate_btn')}
          </button>
        </form>
      )}
    </div>
  );
}

export default function AcceptInvitePage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0b0f19] text-white p-4">
      <React.Suspense fallback={<div className="animate-pulse h-32 w-full max-w-md bg-card rounded-2xl border border-border"></div>}>
        <AcceptInviteForm />
      </React.Suspense>
    </div>
  );
}
