"use client";

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { formatDate } from '@/lib/locale';
import { useLocaleSettings } from '@/components/providers/LocaleProvider';
import { useTranslations, useLocale } from 'next-intl';

export default function BillingPage() {
  const [loadingCheckout, setLoadingCheckout] = useState(false);
  const { locale: tenantLocale, dateFormat: tenantDateFormat } = useLocaleSettings();
  const routeLocale = useLocale();
  const t = useTranslations('Billing');
  
  const activeLocale = routeLocale || tenantLocale || 'en-US';

  const { data: subscription, isLoading, isError } = useQuery({
    queryKey: ['billing_subscription'],
    queryFn: () => apiClient.get('/billing/subscription').then(res => res.data)
  });

  const { data: usage } = useQuery({
    queryKey: ['billing_usage'],
    queryFn: () => apiClient.get('/billing/usage').then(res => res.data)
  });

  const { data: pricing = [] } = useQuery({
    queryKey: ['billing_pricing', activeLocale],
    queryFn: () => apiClient.get(`/billing/pricing?locale=${activeLocale}`).then(res => res.data)
  });

  const planLabels: Record<string, string> = {
    starter: t('plan_starter'),
    scale: t('plan_scale')
  };

  const starterPlan = pricing.find((p: any) => p.plan_id === 'starter');
  const scalePlan = pricing.find((p: any) => p.plan_id === 'scale');
  
  const starterPriceText = starterPlan ? ` (${starterPlan.localized_price}${starterPlan.billing_period})` : '';
  const scalePriceText = scalePlan ? ` (${scalePlan.localized_price}${scalePlan.billing_period})` : '';

  const handleCheckout = async (planId: string) => {
    setLoadingCheckout(true);
    try {
      const res = await apiClient.post('/billing/checkout-session', {
        plan_id: planId,
        locale: activeLocale,
        success_url: window.location.origin + `/${activeLocale}/dashboard/billing?success=true`,
        cancel_url: window.location.origin + `/${activeLocale}/dashboard/billing?canceled=true`,
      });
      if (res.data.url) {
        window.location.href = res.data.url;
      }
    } catch (e) {
      console.error(e);
      alert(t('checkout_error'));
    } finally {
      setLoadingCheckout(false);
    }
  };

  const handlePortal = async () => {
    try {
      const res = await apiClient.post('/billing/portal-session', {
        return_url: window.location.href,
      });
      if (res.data.url) {
        window.location.href = res.data.url;
      }
    } catch (e) {
      console.error(e);
      alert(t('portal_error'));
    }
  };

  if (isLoading) return <div className="p-8 text-emerald-400 font-bold animate-pulse">{t('loading')}</div>;
  if (isError) return <div className="p-8 text-red-400">{t('error')}</div>;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-black tracking-tight">{t('title')}</h1>
        <p className="text-gray-400">{t('subtitle')}</p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <div className="p-6 rounded-2xl bg-card border border-border">
          <h2 className="text-xl font-bold mb-4">{t('current_plan')}</h2>
          <div className="p-4 rounded-xl bg-background border border-border mb-4">
            <p className="text-sm text-gray-400 uppercase tracking-wider font-semibold">{t('active_subscription')}</p>
            <p className="text-3xl font-black text-emerald-400 mt-1 capitalize">{subscription?.plan_id ? (planLabels[subscription.plan_id] ?? subscription.plan_id) : t('free_tier')}</p>
            <p className="text-sm text-gray-400 mt-2">{t('status')} <span className="text-white capitalize">{subscription?.status ? t('active') : t('inactive')}</span></p>
            {subscription?.current_period_end && (
              <p className="text-sm text-gray-400">{t('renews')} {formatDate(subscription.current_period_end, activeLocale, tenantDateFormat)}</p>
            )}
          </div>
          
          {subscription?.plan_id ? (
            <button 
              onClick={handlePortal}
              className="px-6 py-3 bg-white hover:bg-gray-200 text-black font-extrabold rounded-xl transition-all w-full cursor-pointer"
            >
              {t('manage_portal')}
            </button>
          ) : (
            <div className="flex flex-col sm:flex-row gap-4">
              <button 
                onClick={() => handleCheckout('starter')}
                disabled={loadingCheckout}
                className="flex-1 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50 text-sm cursor-pointer"
              >
                {t('buy_starter')}{starterPriceText}
              </button>
              <button 
                onClick={() => handleCheckout('scale')}
                disabled={loadingCheckout}
                className="flex-1 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50 text-sm cursor-pointer"
              >
                {t('buy_scale')}{scalePriceText}
              </button>
            </div>
          )}
        </div>

        <div className="p-6 rounded-2xl bg-card border border-border">
          <h2 className="text-xl font-bold mb-4">{t('feature_limits')}</h2>
          {usage?.length ? (
            <div className="space-y-4">
              {usage.map((u: any) => (
                <div key={u.id} className="flex justify-between items-center border-b border-border pb-4">
                  <div>
                    <p className="font-bold">{u.feature_name}</p>
                    <p className="text-xs text-gray-500">{t('resets')} {formatDate(u.reset_date, activeLocale, tenantDateFormat)}</p>
                  </div>
                  <p className="text-2xl font-black text-emerald-400">{u.usage_count}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">{t('no_usage')}</p>
          )}
        </div>
      </div>
    </div>
  );
}
