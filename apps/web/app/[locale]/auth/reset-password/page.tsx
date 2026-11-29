"use client";

import React, { useState, Suspense } from 'react';
import { ArrowLeft, Lock, CheckCircle2 } from 'lucide-react';
import { useMutation } from '@tanstack/react-query';
import axios from 'axios';
import { useSearchParams } from 'next/navigation';
import { Link } from '@/i18n/routing';
import { useTranslations } from 'next-intl';

function ResetPasswordForm() {
  const t = useTranslations('AuthPages.reset_password');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  const searchParams = useSearchParams();
  const token = searchParams.get('token');

  const resetMutation = useMutation({
    mutationFn: async () => {
      if (!token) throw new Error(t('invalid_token'));
      if (password !== confirmPassword) throw new Error(t('mismatch_error'));

      const res = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/reset-password`, {
        token,
        new_password: password
      });
      return res.data;
    },
    onSuccess: () => {
      setSuccess(true);
      setError('');
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || t('failed_to_reset_password'));
      setSuccess(false);
    },
  });

  return (
    <div className="w-full rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur">
      <div className="space-y-3 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-400/10 text-emerald-300">
          <Lock className="h-5 w-5" />
        </div>
        <h1 className="text-3xl font-black">{t('title')}</h1>
        <p className="text-sm leading-6 text-slate-400">
          {t('subtitle')}
        </p>
      </div>

      {!token && !success && (
        <div className="mt-6 rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {t('invalid_token')}
        </div>
      )}

      {error && (
        <div className="mt-6 rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {success ? (
        <div className="mt-8 space-y-6 text-center">
          <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-4 text-sm flex items-center justify-center gap-3 text-emerald-200">
            <CheckCircle2 className="h-5 w-5" /> {t('success_message')}
          </div>
          <Link href="/auth/login" className="inline-flex items-center justify-center gap-2 text-sm font-semibold text-emerald-300 hover:text-emerald-200">
            <ArrowLeft className="h-4 w-4" /> {t('go_to_login')}
          </Link>
        </div>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            resetMutation.mutate();
          }}
          className="mt-8 space-y-5"
        >
          <div className="space-y-2">
            <label className="text-sm font-semibold text-slate-200">{t('new_password')}</label>
            <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-transparent py-4 text-sm outline-none placeholder:text-slate-500"
                placeholder="••••••••"
              />
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-semibold text-slate-200">{t('confirm_password')}</label>
            <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full bg-transparent py-4 text-sm outline-none placeholder:text-slate-500"
                placeholder="••••••••"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={resetMutation.isPending || !token}
            className="w-full rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400 disabled:opacity-60"
          >
            {resetMutation.isPending ? t('resetting') : t('reset_btn')}
          </button>
        </form>
      )}
    </div>
  );
}

export default function ResetPasswordPage() {
  const t = useTranslations('AuthPages.reset_password');
  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] px-6 py-16 text-white">
      <div className="mx-auto flex min-h-[70vh] max-w-md items-center">
        <Suspense fallback={<div className="w-full rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur text-center animate-pulse">{t('loading')}</div>}>
          <ResetPasswordForm />
        </Suspense>
      </div>
    </div>
  );
}
