"use client";

import React from 'react';
import { ArrowRight, MailCheck, XCircle } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import axios from 'axios';
import { useTranslations } from 'next-intl';

import { Link } from '@/i18n/routing';
import { useAuth } from '@/components/providers/Providers';

function VerifyEmailForm() {
  const t = useTranslations('AuthPages.verify_email');
  const searchParams = useSearchParams();
  const token = searchParams?.get('token');
  const { refreshSession } = useAuth();

  const { isLoading, isError, error } = useQuery({
    queryKey: ['verifyEmail', token],
    queryFn: async () => {
      if (!token) throw new Error(t('missing_token'));
      const res = await axios.get(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/verify-email`, {
        params: { token },
        withCredentials: true,
      });
      if (res.data.tenant_id) {
        localStorage.setItem('tenant_id', res.data.tenant_id);
        await refreshSession('/onboarding');
      }
      return res.data;
    },
    enabled: !!token,
    retry: false,
  });

  return (
    <div className="w-full max-w-md rounded-[32px] border border-white/10 bg-slate-950/85 p-8 text-center shadow-2xl shadow-black/40 backdrop-blur">
      {!token ? (
        <div className="space-y-4">
          <XCircle className="mx-auto h-16 w-16 text-rose-400" />
          <h1 className="text-3xl font-black text-white">{t('invalid_link')}</h1>
          <p className="text-sm leading-6 text-slate-400">{t('missing_token')}</p>
        </div>
      ) : isLoading ? (
        <div className="space-y-4">
          <div className="mx-auto h-14 w-14 animate-spin rounded-full border-4 border-emerald-500/15 border-t-emerald-400" />
          <h1 className="text-3xl font-black text-white">{t('verifying')}</h1>
          <p className="text-sm leading-6 text-slate-400">{t('please_wait')}</p>
        </div>
      ) : isError ? (
        <div className="space-y-4">
          <XCircle className="mx-auto h-16 w-16 text-rose-400" />
          <h1 className="text-3xl font-black text-white">{t('failed')}</h1>
          <p className="text-sm leading-6 text-slate-400">
            {(error as any)?.response?.data?.detail || (error as any)?.message || t('invalid_expired')}
          </p>
          <Link href="/auth/login" className="inline-flex rounded-2xl border border-white/10 bg-white/5 px-5 py-3 font-semibold text-white transition-colors hover:bg-white/10">
            {t('return_to_signin')}
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <MailCheck className="mx-auto h-16 w-16 text-emerald-300" />
          <h1 className="text-3xl font-black text-white">{t('verified')}</h1>
          <p className="text-sm leading-6 text-slate-400">{t('active_ready')}</p>
          <Link
            href="/auth/login"
            className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400"
          >
            {t('continue_to_signin')} <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      )}
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] px-6 py-16 text-white">
      <div className="mx-auto flex min-h-[70vh] max-w-md items-center">
        <React.Suspense fallback={<div className="h-40 w-full animate-pulse rounded-[32px] border border-white/10 bg-white/[0.03]" />}>
          <VerifyEmailForm />
        </React.Suspense>
      </div>
    </div>
  );
}
