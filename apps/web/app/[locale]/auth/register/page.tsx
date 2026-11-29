"use client";

import React, { useMemo, useState } from 'react';
import { Building2, CheckCircle2, ChevronDown, Globe2, LockKeyhole, Mail, User2, ArrowRight } from 'lucide-react';
import { useMutation } from '@tanstack/react-query';
import axios from 'axios';
import { useTranslations } from 'next-intl';

import { Link } from '@/i18n/routing';
import { useAuth } from '@/components/providers/Providers';
import { regionalProfiles, supportedCountries } from '@/lib/workspaceDefaults';

export default function RegisterPage() {
  const t = useTranslations('AuthPages.register');
  const { login } = useAuth();
  const [businessName, setBusinessName] = useState('');
  const [ownerName, setOwnerName] = useState('');
  const [businessEmail, setBusinessEmail] = useState('');
  const [country, setCountry] = useState('United States');
  const [password, setPassword] = useState('');
  const [agreedToTerms, setAgreedToTerms] = useState(false);
  const [error, setError] = useState('');
  const [registered, setRegistered] = useState(false);

  const registerMutation = useMutation({
    mutationFn: async () => {
      const res = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1'}/register`, {
        business_name: businessName,
        owner_name: ownerName,
        business_email: businessEmail,
        country,
        password,
      });
      return res.data;
    },
    onSuccess: async () => {
      setRegistered(true);
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || t('unable_to_create_workspace'));
    },
  });

  const countryLabel = (value: string) => {
    const code = regionalProfiles[value]?.country_code;
    return code ? t(`countries.${code.toLowerCase()}`) : value;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!agreedToTerms) {
      setError(t('accept_terms_error'));
      return;
    }
    registerMutation.mutate();
  };

  if (registered) {
    return (
      <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] text-white flex items-center justify-center px-6">
        <section className="rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur sm:p-10 max-w-md w-full text-center space-y-6">
          <div className="mx-auto w-16 h-16 rounded-full bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <Mail className="w-8 h-8" />
          </div>
          <div className="space-y-2">
            <h2 className="text-3xl font-black">{t('verify_email')}</h2>
            <p className="text-sm text-slate-400 leading-6 font-medium">
              {t.rich('verify_email_sent', {
                email: businessEmail,
                bold: (chunks) => <strong className="text-white">{chunks}</strong>
              })}
            </p>
          </div>
          <Link
            href="/auth/login"
            className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400"
          >
            {t('return_to_signin')} <ArrowRight className="h-4 w-4" />
          </Link>
        </section>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] text-white">
      <div className="mx-auto flex min-h-screen max-w-6xl items-center px-6 py-16">
        <div className="grid w-full gap-10 lg:grid-cols-[0.95fr_1.05fr]">
          <section className="hidden rounded-[32px] border border-white/10 bg-white/[0.03] p-10 shadow-2xl shadow-emerald-950/20 backdrop-blur lg:block">
            <div className="space-y-8">
              <div className="inline-flex items-center rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm font-semibold text-emerald-300">
                {t('create_workspace')}
              </div>
              <div className="space-y-4">
                <h1 className="text-5xl font-black leading-tight">
                  {t('marketing_title')}
                </h1>
                <p className="text-lg leading-8 text-slate-300">
                  {t('marketing_description')}
                </p>
              </div>
              <div className="space-y-4">
                {[
                  t('feature_defaults'),
                  t('feature_mandatory'),
                  t('feature_sync'),
                ].map((item) => (
                  <div key={item} className="flex items-start gap-3 rounded-2xl border border-white/10 bg-black/20 p-4 text-sm text-slate-200">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300" />
                    <span>{item}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur sm:p-10">
            <div className="mx-auto max-w-xl space-y-8">
              <div className="space-y-3">
                <div className="inline-flex items-center rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-slate-300">
                  {t('sign_up_uppercase')}
                </div>
                <div>
                  <h2 className="text-3xl font-black">{t('create_account')}</h2>
                  <p className="mt-2 text-sm leading-6 text-slate-400">
                    {t('subtitle')}
                  </p>
                </div>
              </div>

              {error && (
                <div className="rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                  {error}
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-5">
                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label={t('business_name')} icon={<Building2 className="h-4 w-4 text-slate-500" />}>
                    <input
                      type="text"
                      required
                      value={businessName}
                      onChange={(e) => setBusinessName(e.target.value)}
                      className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                      placeholder={t('business_name_placeholder')}
                    />
                  </Field>

                  <Field label={t('owner_name')} icon={<User2 className="h-4 w-4 text-slate-500" />}>
                    <input
                      type="text"
                      required
                      value={ownerName}
                      onChange={(e) => setOwnerName(e.target.value)}
                      className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                      placeholder={t('owner_name_placeholder')}
                    />
                  </Field>
                </div>

                <Field label={t('business_email')} icon={<Mail className="h-4 w-4 text-slate-500" />}>
                  <input
                    type="email"
                    required
                    value={businessEmail}
                    onChange={(e) => setBusinessEmail(e.target.value)}
                    className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                    placeholder="owner@timberline.com"
                  />
                </Field>

                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label={t('country')} icon={<Globe2 className="h-4 w-4 text-slate-500" />}>
                    <div className="relative w-full">
                      <select
                        value={country}
                        onChange={(e) => setCountry(e.target.value)}
                        className="w-full appearance-none bg-transparent px-3 py-4 pr-10 text-sm outline-none"
                      >
                        {supportedCountries.map((value) => (
                          <option key={value} value={value} className="bg-slate-900">
                            {countryLabel(value)}
                          </option>
                        ))}
                      </select>
                      <ChevronDown className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                    </div>
                  </Field>

                  <Field label={t('password')} icon={<LockKeyhole className="h-4 w-4 text-slate-500" />}>
                    <input
                      type="password"
                      required
                      minLength={8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                      placeholder={t('password')}
                    />
                  </Field>
                </div>

                <label className="flex items-start gap-3 rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-4 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    checked={agreedToTerms}
                    onChange={(e) => setAgreedToTerms(e.target.checked)}
                    className="mt-1 h-4 w-4 rounded border-white/20 bg-slate-900 text-emerald-500 focus:ring-emerald-500"
                  />
                  <span>
                    {t('i_agree')}{' '}
                    <Link href="/terms" className="font-semibold text-emerald-300 hover:text-emerald-200">
                      {t('terms')}
                    </Link>{' '}
                    {t('and')}{' '}
                    <Link href="/privacy" className="font-semibold text-emerald-300 hover:text-emerald-200">
                      {t('privacy')}
                    </Link>
                    .
                  </span>
                </label>

                <button
                  type="submit"
                  disabled={registerMutation.isPending}
                  className="inline-flex w-full items-center justify-center rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {registerMutation.isPending ? t('creating') : t('get_started')}
                </button>
              </form>

              <p className="text-center text-sm text-slate-400">
                {t('already_account')}{' '}
                <Link href="/auth/login" className="font-semibold text-emerald-300 hover:text-emerald-200">
                  {t('sign_in')}
                </Link>
              </p>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

function Field({ label, icon, children }: { label: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <label className="text-sm font-semibold text-slate-200">{label}</label>
      <div className="flex items-center rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
        {icon}
        {children}
      </div>
    </div>
  );
}
