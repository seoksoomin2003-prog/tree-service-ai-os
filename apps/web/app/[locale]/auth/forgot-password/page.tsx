"use client";

import React, { useState } from 'react';
import { ArrowLeft, Mail } from 'lucide-react';
import { useMutation } from '@tanstack/react-query';
import axios from 'axios';
import { useTranslations } from 'next-intl';

import { Link } from '@/i18n/routing';

export default function ForgotPasswordPage() {
  const t = useTranslations('AuthPages.forgot_password');
  const [email, setEmail] = useState('');
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const forgotMutation = useMutation({
    mutationFn: async () => {
      const res = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/forgot-password`, {
        email,
      });
      return res.data;
    },
    onSuccess: () => {
      setSuccess(true);
      setError('');
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || t('failed_to_send_link'));
      setSuccess(false);
    },
  });

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] px-6 py-16 text-white">
      <div className="mx-auto flex min-h-[70vh] max-w-md items-center">
        <div className="w-full rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur">
          <div className="space-y-3 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-400/10 text-emerald-300">
              <Mail className="h-5 w-5" />
            </div>
            <h1 className="text-3xl font-black">{t('title')}</h1>
            <p className="text-sm leading-6 text-slate-400">
              {t('subtitle')}
            </p>
          </div>

          {error && (
            <div className="mt-6 rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          {success ? (
            <div className="mt-8 space-y-6 text-center">
              <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-4 text-sm text-emerald-200">
                {t('success_message')}
              </div>
              <Link href="/auth/login" className="inline-flex items-center justify-center gap-2 text-sm font-semibold text-emerald-300 hover:text-emerald-200">
                <ArrowLeft className="h-4 w-4" /> {t('back_to_signin')}
              </Link>
            </div>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                forgotMutation.mutate();
              }}
              className="mt-8 space-y-5"
            >
              <div className="space-y-2">
                <label className="text-sm font-semibold text-slate-200">{t('email')}</label>
                <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full bg-transparent py-4 text-sm outline-none placeholder:text-slate-500"
                    placeholder="owner@timberline.com"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={forgotMutation.isPending}
                className="w-full rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400 disabled:opacity-60"
              >
                {forgotMutation.isPending ? t('sending') : t('send_link')}
              </button>

              <div className="text-center">
                <Link href="/auth/login" className="inline-flex items-center justify-center gap-2 text-sm text-slate-400 hover:text-white">
                  <ArrowLeft className="h-4 w-4" /> {t('back_to_signin')}
                </Link>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
