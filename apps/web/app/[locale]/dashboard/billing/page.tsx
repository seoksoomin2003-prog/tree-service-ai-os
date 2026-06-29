"use client";

import React, { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';

export default function BillingPage() {
  const [loadingCheckout, setLoadingCheckout] = useState(false);
  
  const { data: subscription, isLoading, isError } = useQuery({
    queryKey: ['billing_subscription'],
    queryFn: () => apiClient.get('/billing/subscription').then(res => res.data)
  });

  const { data: usage } = useQuery({
    queryKey: ['billing_usage'],
    queryFn: () => apiClient.get('/billing/usage').then(res => res.data)
  });

  const handleCheckout = async (planId: string) => {
    setLoadingCheckout(true);
    try {
      const res = await apiClient.post('/billing/checkout-session', {
        plan_id: planId,
        success_url: window.location.origin + '/dashboard/billing?success=true',
        cancel_url: window.location.origin + '/dashboard/billing?canceled=true',
      });
      if (res.data.url) {
        window.location.href = res.data.url;
      }
    } catch (e) {
      console.error(e);
      alert('Failed to launch checkout');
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
      alert('Failed to launch portal');
    }
  };

  if (isLoading) return <div className="p-8 text-emerald-400 font-bold animate-pulse">Loading billing data...</div>;
  if (isError) return <div className="p-8 text-red-400">Failed to load billing portal. Please check connection.</div>;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-black tracking-tight">Billing & Subscriptions</h1>
        <p className="text-gray-400">Manage your SaaS entitlements, view invoices, and upgrade features.</p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <div className="p-6 rounded-2xl bg-card border border-border">
          <h2 className="text-xl font-bold mb-4">Current Plan</h2>
          <div className="p-4 rounded-xl bg-background border border-border mb-4">
            <p className="text-sm text-gray-400 uppercase tracking-wider font-semibold">Active Subscription</p>
            <p className="text-3xl font-black text-emerald-400 mt-1 capitalize">{subscription?.plan_id || 'Free Tier'}</p>
            <p className="text-sm text-gray-400 mt-2">Status: <span className="text-white capitalize">{subscription?.status || 'inactive'}</span></p>
            {subscription?.current_period_end && (
              <p className="text-sm text-gray-400">Renews: {new Date(subscription.current_period_end).toLocaleDateString()}</p>
            )}
          </div>
          
          {subscription?.plan_id ? (
            <button 
              onClick={handlePortal}
              className="px-6 py-3 bg-white hover:bg-gray-200 text-black font-extrabold rounded-xl transition-all w-full"
            >
              Manage in Stripe Portal
            </button>
          ) : (
            <div className="flex gap-4">
              <button 
                onClick={() => handleCheckout('starter')}
                disabled={loadingCheckout}
                className="flex-1 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50"
              >
                Buy Starter
              </button>
              <button 
                onClick={() => handleCheckout('scale')}
                disabled={loadingCheckout}
                className="flex-1 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50"
              >
                Buy Scale
              </button>
            </div>
          )}
        </div>

        <div className="p-6 rounded-2xl bg-card border border-border">
          <h2 className="text-xl font-bold mb-4">Feature Usage Limits</h2>
          {usage?.length ? (
            <div className="space-y-4">
              {usage.map((u: any) => (
                <div key={u.id} className="flex justify-between items-center border-b border-border pb-4">
                  <div>
                    <p className="font-bold">{u.feature_name}</p>
                    <p className="text-xs text-gray-500">Resets: {new Date(u.reset_date).toLocaleDateString()}</p>
                  </div>
                  <p className="text-2xl font-black text-emerald-400">{u.usage_count}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No metered usage recorded for this billing cycle.</p>
          )}
        </div>
      </div>
    </div>
  );
}
