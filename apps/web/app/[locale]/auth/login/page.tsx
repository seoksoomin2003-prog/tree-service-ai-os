"use client";

import { useState } from 'react';
import { ArrowRight, LockKeyhole, Mail } from 'lucide-react';

import { Link } from '@/i18n/routing';
import { useAuth } from '@/components/providers/Providers';

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await login(email, password);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Unable to sign in');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.18),_transparent_35%),#0b1120] text-white">
      <div className="mx-auto flex min-h-screen max-w-6xl items-center px-6 py-16">
        <div className="grid w-full gap-10 lg:grid-cols-[1.1fr_0.9fr]">
          <section className="hidden rounded-[32px] border border-white/10 bg-white/[0.03] p-10 shadow-2xl shadow-emerald-950/20 backdrop-blur lg:block">
            <div className="max-w-lg space-y-8">
              <div className="inline-flex items-center rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm font-semibold text-emerald-300">
                ArborAI Workspace Access
              </div>
              <div className="space-y-4">
                <h1 className="text-5xl font-black leading-tight">
                  Run your tree service operation from one polished control plane.
                </h1>
                <p className="text-lg leading-8 text-slate-300">
                  Sign in to dispatch crews, manage customers, review AI-assisted risk analysis, and keep billing in sync without exposing internal workspace IDs.
                </p>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                {[
                  'Secure workspace sessions',
                  'Fast onboarding into your workspace',
                  'Company and regional setup sync',
                  'Production-ready auth states',
                ].map((item) => (
                  <div key={item} className="rounded-2xl border border-white/10 bg-black/20 p-4 text-sm text-slate-200">
                    {item}
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="rounded-[32px] border border-white/10 bg-slate-950/80 p-8 shadow-2xl shadow-black/40 backdrop-blur sm:p-10">
            <div className="mx-auto max-w-md space-y-8">
              <div className="space-y-3">
                <div className="inline-flex items-center rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-slate-300">
                  Sign In
                </div>
                <div>
                  <h2 className="text-3xl font-black">Welcome back</h2>
                  <p className="mt-2 text-sm leading-6 text-slate-400">
                    Use your business email and password to access ArborAI.
                  </p>
                </div>
              </div>

              {error && (
                <div className="rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                  {error}
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-5">
                <div className="space-y-2">
                  <label className="text-sm font-semibold text-slate-200">Email</label>
                  <div className="flex items-center rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
                    <Mail className="h-4 w-4 text-slate-500" />
                    <input
                      type="email"
                      required
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                      placeholder="owner@timberline.com"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-semibold text-slate-200">Password</label>
                  <div className="flex items-center rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
                    <LockKeyhole className="h-4 w-4 text-slate-500" />
                    <input
                      type="password"
                      required
                      autoComplete="current-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full bg-transparent px-3 py-4 text-sm outline-none placeholder:text-slate-500"
                      placeholder="Enter your password"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between text-sm">
                  <Link href="/auth/forgot-password" className="font-semibold text-emerald-300 transition-colors hover:text-emerald-200">
                    Forgot Password
                  </Link>
                  <Link href="/auth/register" className="text-slate-400 transition-colors hover:text-white">
                    Create Account
                  </Link>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-4 py-4 text-sm font-extrabold text-slate-950 transition-all hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {loading ? 'Signing In…' : 'Sign In'}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
