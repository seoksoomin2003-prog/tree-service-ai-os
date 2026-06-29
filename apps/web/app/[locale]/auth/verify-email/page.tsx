"use client";

import React from 'react';
import { ArrowRight, MailCheck, XCircle } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import axios from 'axios';

import { Link } from '@/i18n/routing';
import { useAuth } from '@/components/providers/Providers';

function VerifyEmailForm() {
  const searchParams = useSearchParams();
  const token = searchParams?.get('token');
  const { refreshSession } = useAuth();

  const { isLoading, isError, error } = useQuery({
    queryKey: ['verifyEmail', token],
    queryFn: async () => {
      if (!token) throw new Error('Missing token');
      const res = await axios.get(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/verify-email`, {
        params: { token },
      });
      if (res.data.access_token && res.data.tenant_id) {
        localStorage.setItem('jwt_token', res.data.access_token);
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
          <h1 className="text-3xl font-black text-white">Invalid Verification Link</h1>
          <p className="text-sm leading-6 text-slate-400">This link is missing the verification token.</p>
        </div>
      ) : isLoading ? (
        <div className="space-y-4">
          <div className="mx-auto h-14 w-14 animate-spin rounded-full border-4 border-emerald-500/15 border-t-emerald-400" />
          <h1 className="text-3xl font-black text-white">Verifying your email…</h1>
          <p className="text-sm leading-6 text-slate-400">Please wait while we activate your account.</p>
        </div>
      ) : isError ? (
        <div className="space-y-4">
          <XCircle className="mx-auto h-16 w-16 text-rose-400" />
          <h1 className="text-3xl font-black text-white">Verification Failed</h1>
          <p className="text-sm leading-6 text-slate-400">
            {(error as any)?.response?.data?.detail || 'This verification link is invalid or expired.'}
          </p>
          <Link href="/auth/login" className="inline-flex rounded-2xl border border-white/10 bg-white/5 px-5 py-3 font-semibold text-white transition-colors hover:bg-white/10">
            Return to Sign In
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <MailCheck className="mx-auto h-16 w-16 text-emerald-300" />
          <h1 className="text-3xl font-black text-white">Email Verified</h1>
          <p className="text-sm leading-6 text-slate-400">Your ArborAI account is active and ready to use.</p>
          <Link
            href="/auth/login"
            className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400"
          >
            Continue to Sign In <ArrowRight className="h-4 w-4" />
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
