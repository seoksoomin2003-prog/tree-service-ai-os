"use client";

import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiClient } from '@/lib/api';
import { countryDefaults, supportedCountries, supportedCurrencies, supportedLanguages, supportedTimezones } from '@/lib/workspaceDefaults';

export default function RegionalSettingsPage() {
  const queryClient = useQueryClient();
  const [message, setMessage] = useState('');
  const [formData, setFormData] = useState({
    country: 'United States',
    default_language: 'en',
    default_currency: 'USD',
    timezone: 'America/New_York',
  });

  const { isLoading } = useQuery({
    queryKey: ['company'],
    queryFn: async () => {
      const res = await apiClient.get('/company');
      setFormData({
        country: res.data.country || 'United States',
        default_language: res.data.default_language || 'en',
        default_currency: res.data.default_currency || 'USD',
        timezone: res.data.timezone || 'America/New_York',
      });
      return res.data;
    },
  });

  const updateRegional = useMutation({
    mutationFn: async () => apiClient.put('/company', formData),
    onSuccess: async () => {
      setMessage('Regional settings updated successfully.');
      await queryClient.invalidateQueries({ queryKey: ['company'] });
    },
  });

  useEffect(() => {
    if (!message) return;
    const timeout = setTimeout(() => setMessage(''), 3000);
    return () => clearTimeout(timeout);
  }, [message]);

  if (isLoading) {
    return <div className="h-32 animate-pulse rounded-2xl border border-border bg-card" />;
  }

  return (
    <div className="max-w-4xl space-y-8 pb-16">
      {message && <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-300">{message}</div>}

      <div className="rounded-3xl border border-border bg-card p-6 space-y-5">
        <div>
          <h2 className="text-xl font-bold text-white">Regional Settings</h2>
          <p className="text-sm text-gray-400">Control language, currency, timezone, and country defaults for your workspace.</p>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <SelectField
            label="Country"
            value={formData.country}
            onChange={(value) => {
              const defaults = countryDefaults[value as keyof typeof countryDefaults];
              setFormData({
                country: value,
                default_language: defaults.language,
                default_currency: defaults.currency,
                timezone: defaults.timezone,
              });
            }}
            options={supportedCountries}
          />
          <SelectField label="Language" value={formData.default_language} onChange={(value) => setFormData((prev) => ({ ...prev, default_language: value }))} options={supportedLanguages.map((item) => item.value)} labels={Object.fromEntries(supportedLanguages.map((item) => [item.value, item.label]))} />
          <SelectField label="Currency" value={formData.default_currency} onChange={(value) => setFormData((prev) => ({ ...prev, default_currency: value }))} options={supportedCurrencies} />
          <SelectField label="Timezone" value={formData.timezone} onChange={(value) => setFormData((prev) => ({ ...prev, timezone: value }))} options={supportedTimezones} />
        </div>
      </div>

      <div className="flex justify-end">
        <button onClick={() => updateRegional.mutate()} disabled={updateRegional.isPending} className="rounded-2xl bg-emerald-500 px-6 py-3 text-sm font-extrabold text-black transition-all hover:bg-emerald-400 disabled:opacity-60">
          {updateRegional.isPending ? 'Saving…' : 'Save Regional Settings'}
        </button>
      </div>
    </div>
  );
}

function SelectField({
  label,
  value,
  onChange,
  options,
  labels = {},
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: string[];
  labels?: Record<string, string>;
}) {
  return (
    <div className="space-y-2">
      <label className="text-xs font-bold uppercase tracking-wider text-gray-400">{label}</label>
      <div className="rounded-2xl border border-border bg-background px-4">
        <select value={value} onChange={(e) => onChange(e.target.value)} className="w-full bg-transparent py-4 text-sm outline-none text-white">
          {options.map((option) => (
            <option key={option} value={option} className="bg-slate-950">
              {labels[option] || option}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
