"use client";

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Link } from '@/i18n/routing';
import { useTranslations } from 'next-intl';
import { Sparkles, Calendar, Activity, ChevronRight, DollarSign, Briefcase } from 'lucide-react';
import { formatNumber } from '@/lib/locale';
import { useLocaleSettings } from '@/components/providers/LocaleProvider';

export default function DashboardOverview() {
  const t = useTranslations('Dashboard');
  const { locale } = useLocaleSettings();
  
  const { data: jobs, isLoading: loadingJobs } = useQuery({
    queryKey: ['jobs'],
    queryFn: () => apiClient.get('/jobs').then(res => res.data)
  });

  const { data: billing, isLoading: loadingBilling } = useQuery({
    queryKey: ['billing_subscription'],
    queryFn: () => apiClient.get('/billing/subscription').then(res => res.data)
  });

  const activeJobs = jobs?.filter((j: any) => j.status === 'in_progress' || j.status === 'scheduled').length || 0;
  const totalJobs = jobs?.length || 0;

  const subscriptionStatusLabels: Record<string, string> = {
    active: t('subscription_status_active'),
    inactive: t('subscription_status_inactive'),
    trialing: t('subscription_status_trialing'),
    past_due: t('subscription_status_past_due'),
    canceled: t('subscription_status_canceled')
  };

  return (
    <div className="space-y-10 animate-fade-in max-w-6xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/[0.06] pb-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">{t('welcome')}</h1>
          <p className="text-muted text-sm mt-1">{t('monitoring_summary')}</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-xs font-semibold text-emerald-400/80 uppercase tracking-widest font-mono">{t('operations_live')}</span>
        </div>
      </div>

      {/* Grid widgets */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Metric Card 1 */}
        <div className="glass-panel glass-panel-hover p-6 rounded-2xl relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
            <Briefcase className="w-16 h-16 text-emerald-400" />
          </div>
          <p className="text-xs text-muted font-bold uppercase tracking-wider">{t('active_jobs')}</p>
          {loadingJobs ? (
            <div className="h-10 mt-3 bg-white/5 rounded animate-pulse w-24" />
          ) : (
            <p className="text-4xl font-extrabold text-white mt-3 flex items-baseline gap-1">
              {formatNumber(activeJobs, locale)}
              <span className="text-lg text-muted font-normal">/ {formatNumber(totalJobs, locale)}</span>
            </p>
          )}
          <span className="text-xs text-muted/80 mt-3 block">{t('active_jobs_caption')}</span>
        </div>

        {/* Metric Card 2 */}
        <div className="glass-panel glass-panel-hover p-6 rounded-2xl relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
            <Activity className="w-16 h-16 text-emerald-400" />
          </div>
          <p className="text-xs text-muted font-bold uppercase tracking-wider">{t('pending_quotes')}</p>
          <p className="text-4xl font-extrabold text-white mt-3">--</p>
          <span className="text-xs text-muted/80 mt-3 block">{t('pending_quotes_caption')}</span>
        </div>

        {/* Metric Card 3 */}
        <div className="glass-panel glass-panel-hover p-6 rounded-2xl relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
            <DollarSign className="w-16 h-16 text-emerald-400" />
          </div>
          <p className="text-xs text-muted font-bold uppercase tracking-wider">{t('total_revenue')}</p>
          {loadingBilling ? (
            <div className="h-10 mt-3 bg-white/5 rounded animate-pulse w-32" />
          ) : (
            <p className="text-lg font-bold text-emerald-400 mt-4 capitalize">{billing?.status ? (subscriptionStatusLabels[billing.status] ?? billing.status) : t('no_active_plan')}</p>
          )}
          <span className="text-xs text-muted/80 mt-3 block">
            {billing?.plan_id ? t('plan_active', {planId: billing.plan_id}) : t('subscribe_via_billing')}
          </span>
        </div>
      </div>

      {/* Hero AI Portal banner */}
      <div className="relative rounded-2xl overflow-hidden border border-emerald-500/20 bg-gradient-to-r from-emerald-950/20 via-background to-teal-950/10 p-8 flex flex-col md:flex-row md:items-center justify-between gap-6 shadow-premium">
        <div className="space-y-2 max-w-xl">
          <div className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-xs font-bold text-emerald-400">
            <Sparkles className="w-3 h-3" /> {t('ai_engine_badge')}
          </div>
          <h3 className="font-bold text-white text-xl">{t('ai_vision_estimator')}</h3>
          <p className="text-sm text-muted leading-relaxed">{t('ai_vision_estimator_description')}</p>
        </div>
        <Link href="/dashboard/ai" className="premium-btn-primary flex items-center gap-2 group whitespace-nowrap">
          {t('open_ai_portal')}
          <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
        </Link>
      </div>

      {/* Quick Action / Operational Feeds layout */}
      <div className="grid md:grid-cols-2 gap-8">
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="text-lg font-bold text-white">{t('system_tasks')}</h3>
          <div className="divide-y divide-white/[0.06] text-sm">
            <div className="py-3 flex justify-between items-center">
              <span className="text-muted">{t('task_db_migrations')}</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-mono">{t('task_status_applied')}</span>
            </div>
            <div className="py-3 flex justify-between items-center">
              <span className="text-muted">{t('task_email_worker')}</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-mono">{t('task_status_active')}</span>
            </div>
            <div className="py-3 flex justify-between items-center">
              <span className="text-muted">{t('task_stripe_webhook')}</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-mono">{t('task_status_listening')}</span>
            </div>
          </div>
        </div>

        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="text-lg font-bold text-white">{t('quick_actions')}</h3>
          <div className="grid grid-cols-2 gap-4">
            <Link href="/dashboard/jobs" className="p-4 rounded-xl bg-white/5 border border-white/[0.06] hover:bg-white/10 hover:border-white/[0.12] transition-all text-center">
              <span className="block text-sm font-bold text-white">{t('manage_jobs')}</span>
              <span className="text-[10px] text-muted">{t('manage_jobs_caption')}</span>
            </Link>
            <Link href="/dashboard/customers" className="p-4 rounded-xl bg-white/5 border border-white/[0.06] hover:bg-white/10 hover:border-white/[0.12] transition-all text-center">
              <span className="block text-sm font-bold text-white">{t('add_customer')}</span>
              <span className="text-[10px] text-muted">{t('add_customer_caption')}</span>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
