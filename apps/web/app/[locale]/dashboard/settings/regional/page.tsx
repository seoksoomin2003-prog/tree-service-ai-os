"use client";

import React, { useEffect, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiClient } from '@/lib/api';
import { 
  regionalProfiles, 
  supportedCountries, 
  supportedCurrencies, 
  supportedLanguages, 
  supportedTimezones,
  supportedMeasurementSystems,
  supportedTimeFormats 
} from '@/lib/workspaceDefaults';
import { useLocale, useTranslations } from 'next-intl';
import { useRouter, usePathname, locales as routeLocales } from '@/i18n/routing';
import { useAuth } from '@/components/providers/Providers';
import { SearchableSelect } from '@/components/ui/SearchableSelect';

// Every language the app ships, plus regional locales that only affect formatting and pricing.
const localeOptions = Array.from(new Set<string>([...routeLocales, 'en-AE', 'ar-AE', 'en-SG', 'en-ZA']));

export default function RegionalSettingsPage() {
  const t = useTranslations('SettingsRegional');
  const queryClient = useQueryClient();
  const locale = useLocale();
  const router = useRouter();
  const pathname = usePathname();
  const { refreshSession } = useAuth();
  const [message, setMessage] = useState('');
  const localePickedByUser = useRef(false);
  const [formData, setFormData] = useState({
    country: 'United States',
    default_language: 'en',
    default_currency: 'USD',
    timezone: 'America/New_York',
    locale: 'en-US',
    measurement_system: 'Imperial',
    time_format: '12h',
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
        locale: res.data.locale || 'en-US',
        measurement_system: res.data.measurement_system || 'Imperial',
        time_format: res.data.time_format || '12h',
      });
      return res.data;
    },
  });

  const updateRegional = useMutation({
    mutationFn: async () => apiClient.put('/company', formData),
    onSuccess: async () => {
      setMessage(t('regional_updated'));
      await queryClient.invalidateQueries({ queryKey: ['company'] });
      await refreshSession();
      
      // The workspace locale drives formatting and pricing; the display language is
      // each person's own choice. Follow the workspace locale only when the user
      // picked it in this form, and only if the app is available in it. Otherwise
      // saving any regional setting would throw a Korean user back to English.
      const nextLocale = formData.locale as (typeof routeLocales)[number];
      if (localePickedByUser.current && nextLocale !== locale && routeLocales.includes(nextLocale)) {
        document.cookie = `NEXT_LOCALE=${nextLocale}; path=/; max-age=31536000; SameSite=Lax`;
        router.replace(pathname, { locale: nextLocale });
      }
      localePickedByUser.current = false;
    },
  });

  useEffect(() => {
    if (!message) return;
    const timeout = setTimeout(() => setMessage(''), 3000);
    return () => clearTimeout(timeout);
  }, [message]);

  const handleCountryChange = (countryName: string) => {
    const profile = regionalProfiles[countryName];
    if (!profile) return;
    setFormData({
      country: countryName,
      default_language: profile.default_language,
      default_currency: profile.default_currency,
      timezone: profile.timezone,
      locale: profile.locale,
      measurement_system: profile.measurement_system,
      time_format: profile.time_format,
    });
  };

  if (isLoading) {
    return <div className="h-32 animate-pulse rounded-2xl border border-border bg-card" />;
  }

  const countryOptions = supportedCountries.map((c) => {
    const p = regionalProfiles[c];
    return {
      value: c,
      label: p && t.has(`countries.${p.country_code}`) ? t(`countries.${p.country_code}`) : c,
      sublabel: p ? `${p.default_currency} • ${p.timezone}` : undefined,
    };
  });

  const measurementSystemLabels: Record<string, string> = {
    Imperial: t('measurement_imperial'),
    Metric: t('measurement_metric'),
  };

  const timeFormatLabels: Record<string, string> = {
    '12h': t('time_format_12h'),
    '24h': t('time_format_24h'),
  };

  const languageOptions = supportedLanguages.map((l) => ({
    value: l.value,
    label: l.label,
  }));

  return (
    <div className="max-w-4xl space-y-8 pb-16">
      {message && (
        <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-300">
          {message}
        </div>
      )}

      <div className="rounded-3xl border border-border bg-card p-6 space-y-6">
        <div>
          <h2 className="text-xl font-bold text-white">{t('title')}</h2>
          <p className="text-sm text-gray-400">
            {t('description')}
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <SearchableSelect
            label={t('country_label')}
            value={formData.country}
            onChange={handleCountryChange}
            options={countryOptions}
          />
          <SearchableSelect
            label={t('language_label')}
            value={formData.default_language}
            onChange={(val) => setFormData((prev) => ({ ...prev, default_language: val }))}
            options={languageOptions}
          />
          <SearchableSelect
            label={t('currency_label')}
            value={formData.default_currency}
            onChange={(val) => setFormData((prev) => ({ ...prev, default_currency: val }))}
            options={supportedCurrencies}
          />
          <SearchableSelect
            label={t('timezone_label')}
            value={formData.timezone}
            onChange={(val) => setFormData((prev) => ({ ...prev, timezone: val }))}
            options={supportedTimezones}
          />
          <SelectField
            label={t('locale_label')}
            value={formData.locale}
            onChange={(val) => {
              localePickedByUser.current = true;
              setFormData((prev) => ({ ...prev, locale: val }));
            }}
            options={localeOptions}
          />
          <SelectField
            label={t('measurement_system_label')}
            value={formData.measurement_system}
            onChange={(val) => setFormData((prev) => ({ ...prev, measurement_system: val }))}
            options={supportedMeasurementSystems}
            labels={measurementSystemLabels}
          />
          <SelectField
            label={t('time_format_label')}
            value={formData.time_format}
            onChange={(val) => setFormData((prev) => ({ ...prev, time_format: val }))}
            options={supportedTimeFormats}
            labels={timeFormatLabels}
          />
        </div>
      </div>

      <div className="flex justify-end">
        <button
          onClick={() => updateRegional.mutate()}
          disabled={updateRegional.isPending}
          className="rounded-2xl bg-emerald-500 px-6 py-3 text-sm font-extrabold text-black transition-all hover:bg-emerald-400 disabled:opacity-60"
        >
          {updateRegional.isPending ? t('saving') : t('save_regional_settings')}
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
      <div className="rounded-2xl border border-white/10 bg-slate-900/90 px-4">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="w-full bg-transparent py-3.5 text-sm outline-none text-white"
        >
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
