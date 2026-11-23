"use client";

import React, { useEffect, useMemo, useState } from 'react';
import { Building2, CheckCircle2, ChevronRight, Globe2, Loader2, MapPin, Phone, UploadCloud, User2, FileText, Users, Clock, Settings, Bell } from 'lucide-react';
import { useMutation, useQuery } from '@tanstack/react-query';

import { useAuth } from '@/components/providers/Providers';
import { useRouter } from '@/i18n/routing';
import { apiClient } from '@/lib/api';
import { 
  regionalProfiles,
  countryDefaults, 
  supportedCountries, 
  supportedCurrencies, 
  supportedLanguages, 
  supportedTimezones,
  supportedDateFormats,
  supportedMeasurementUnits
} from '@/lib/workspaceDefaults';
import { SearchableSelect } from '@/components/ui/SearchableSelect';

type Step = 1 | 2 | 3 | 4 | 5;

export default function OnboardingPage() {
  const router = useRouter();
  const { user, isLoading: authLoading, refreshSession } = useAuth();
  const [step, setStep] = useState<Step>(1);
  const [previewLogo, setPreviewLogo] = useState<string>('');
  const [formData, setFormData] = useState({
    business_name: '',
    owner_name: '',
    business_email: '',
    subdomain: '',
    logo_url: '',
    address: '',
    phone: '',
    website: '',
    tax_id: '',
    country: 'United States',
    language: 'en',
    currency: 'USD',
    timezone: 'America/New_York',
    date_format: 'MM/DD/YYYY',
    measurement_units: 'imperial',
    locale: 'en-US',
    measurement_system: 'Imperial',
    time_format: '12h',
    crew_size: '',
    typical_jobs: '',
    working_hours: '',
    notification_preferences: 'email',
  });
  const [error, setError] = useState('');

  useEffect(() => {
    if (!authLoading && !user) {
      router.push('/auth/login');
    }
  }, [authLoading, router, user]);

  const onboardingQuery = useQuery({
    queryKey: ['onboarding'],
    queryFn: async () => {
      const res = await apiClient.get('/onboarding');
      return res.data;
    },
    enabled: !!user,
  });

  useEffect(() => {
    if (!onboardingQuery.data) return;

    if (onboardingQuery.data.onboarding_complete) {
      refreshSession('/dashboard');
      return;
    }

    setFormData({
      business_name: onboardingQuery.data.business_name || '',
      owner_name: onboardingQuery.data.owner_name || '',
      business_email: onboardingQuery.data.business_email || '',
      subdomain: onboardingQuery.data.subdomain || '',
      logo_url: onboardingQuery.data.logo_path || '',
      address: onboardingQuery.data.address || '',
      phone: onboardingQuery.data.phone || '',
      website: onboardingQuery.data.website || '',
      tax_id: onboardingQuery.data.tax_id || '',
      country: onboardingQuery.data.country || 'United States',
      language: onboardingQuery.data.language || 'en',
      currency: onboardingQuery.data.currency || 'USD',
      timezone: onboardingQuery.data.timezone || 'America/New_York',
      date_format: onboardingQuery.data.date_format || 'MM/DD/YYYY',
      measurement_units: onboardingQuery.data.measurement_units || 'imperial',
      locale: onboardingQuery.data.locale || 'en-US',
      measurement_system: onboardingQuery.data.measurement_system || 'Imperial',
      time_format: onboardingQuery.data.time_format || '12h',
      crew_size: onboardingQuery.data.crew_size || '',
      typical_jobs: onboardingQuery.data.typical_jobs || '',
      working_hours: onboardingQuery.data.working_hours || '',
      notification_preferences: onboardingQuery.data.notification_preferences || 'email',
    });
    setPreviewLogo(onboardingQuery.data.logo_url || '');
  }, [onboardingQuery.data, refreshSession]);

  const uploadLogoMutation = useMutation({
    mutationFn: async (file: File) => {
      const payload = new FormData();
      payload.append('file', file);
      const res = await apiClient.post('/storage/upload', payload, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return res.data;
    },
    onSuccess: (data) => {
      setFormData((prev) => ({ ...prev, logo_url: data.bucket_path }));
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || 'Logo upload failed');
    },
  });

  const finishMutation = useMutation({
    mutationFn: async () => {
      const res = await apiClient.put('/onboarding', formData);
      return res.data;
    },
    onSuccess: async () => {
      await refreshSession('/dashboard');
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || 'Unable to finish onboarding');
    },
  });

  const stepCompletion = useMemo(
    () => ({
      1: Boolean(formData.subdomain),
      2: Boolean(formData.business_name && formData.address && formData.phone),
      3: Boolean(formData.country && formData.language && formData.currency && formData.timezone && formData.date_format && formData.measurement_units),
      4: Boolean(formData.crew_size || formData.typical_jobs || formData.working_hours || formData.notification_preferences),
      5: false,
    }),
    [formData]
  );

  const handleCountryChange = (country: string) => {
    const defaults = countryDefaults[country as keyof typeof countryDefaults];
    setFormData((prev) => ({
      ...prev,
      country,
      language: defaults.language,
      currency: defaults.currency,
      timezone: defaults.timezone,
      date_format: defaults.date_format,
      measurement_units: defaults.measurement_units,
      locale: defaults.locale,
      measurement_system: defaults.measurement_system,
      time_format: defaults.time_format,
    }));
  };

  if (authLoading || onboardingQuery.isLoading) {
    return (
      <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] px-6 py-16 text-white">
        <div className="mx-auto flex min-h-[70vh] max-w-5xl items-center justify-center">
          <div className="flex items-center gap-3 text-emerald-300">
            <Loader2 className="h-5 w-5 animate-spin" />
            Loading onboarding workspace…
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(16,185,129,0.16),_transparent_35%),#0b1120] px-6 py-10 text-white">
      <div className="mx-auto max-w-6xl">
        <div className="grid gap-8 lg:grid-cols-[280px_1fr]">
          <aside className="rounded-[32px] border border-white/10 bg-white/[0.03] p-6 shadow-2xl shadow-black/30 backdrop-blur">
            <div className="space-y-3">
              <p className="text-xs font-semibold uppercase tracking-[0.26em] text-emerald-300">Workspace Setup</p>
              <h1 className="text-3xl font-black">Complete onboarding</h1>
              <p className="text-sm leading-6 text-slate-400">
                Personalize your workspace before accessing your dashboard.
              </p>
            </div>

            <div className="mt-8 space-y-3">
              {[
                { id: 1, title: 'Welcome' },
                { id: 2, title: 'Company Profile' },
                { id: 3, title: 'Regional Settings' },
                { id: 4, title: 'Business Preferences' },
                { id: 5, title: 'Workspace Ready' },
              ].map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setStep(item.id as Step)}
                  className={`flex w-full items-center justify-between rounded-2xl border px-4 py-4 text-left transition-all ${
                    step === item.id
                      ? 'border-emerald-400/40 bg-emerald-400/10 text-white'
                      : 'border-white/10 bg-black/15 text-slate-300 hover:border-white/20'
                  }`}
                >
                  <div>
                    <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Step {item.id}</p>
                    <p className="mt-1 text-sm font-semibold">{item.title}</p>
                  </div>
                  {stepCompletion[item.id as 1 | 2 | 3 | 4 | 5] ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-300" />
                  ) : (
                    <ChevronRight className="h-5 w-5 text-slate-500" />
                  )}
                </button>
              ))}
            </div>
          </aside>

          <section className="rounded-[32px] border border-white/10 bg-slate-950/85 p-8 shadow-2xl shadow-black/40 backdrop-blur sm:p-10">
            {error && (
              <div className="mb-6 rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                {error}
              </div>
            )}

            {step === 1 && (
              <div className="space-y-8">
                <div className="space-y-4">
                  <div className="inline-flex items-center rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm font-semibold text-emerald-300">
                    🎉 Your ArborAI workspace is ready
                  </div>
                  <h2 className="text-4xl font-black">Let’s personalize it in under 2 minutes.</h2>
                  <p className="text-lg leading-8 text-slate-300">
                    We've automatically reserved a workspace URL based on your business name. You can edit it now or continue.
                  </p>
                </div>

                <div className="rounded-3xl border border-white/10 bg-white/[0.03] p-6 sm:p-8">
                  <div className="space-y-4">
                    <label className="text-sm font-semibold text-slate-200">Workspace URL</label>
                    <div className="flex items-center overflow-hidden rounded-2xl border border-white/10 bg-black/20 focus-within:border-emerald-400/60">
                      <input 
                        value={formData.subdomain} 
                        onChange={(e) => setFormData((prev) => ({ ...prev, subdomain: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, '') }))} 
                        className="w-full bg-transparent px-4 py-4 text-sm font-medium outline-none sm:text-lg" 
                        placeholder="your-team" 
                      />
                      <span className="bg-white/5 px-4 py-4 text-sm font-medium text-slate-400 sm:text-lg border-l border-white/10">.arborai.app</span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-8">
                <Header eyebrow="Step 2" title="Company Profile" description="Set the company details that will appear on invoices, quotes, and your team profile." />

                <div className="flex flex-col items-start gap-6 rounded-3xl border border-white/10 bg-white/[0.03] p-6 sm:flex-row sm:items-center">
                  <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-3xl border border-white/10 bg-black/20">
                    {previewLogo ? (
                      <img src={previewLogo} alt="Company logo preview" className="h-full w-full object-contain p-3" />
                    ) : (
                      <Building2 className="h-8 w-8 text-slate-500" />
                    )}
                  </div>
                  <div className="space-y-3">
                    <p className="text-sm leading-6 text-slate-400">
                      Upload your company logo. PNG, JPG, or WEBP up to 20MB.
                    </p>
                    <label className="inline-flex cursor-pointer items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-semibold text-white hover:bg-white/10">
                      <UploadCloud className="h-4 w-4" />
                      {uploadLogoMutation.isPending ? 'Uploading…' : 'Upload Logo'}
                      <input
                        type="file"
                        accept="image/png,image/jpeg,image/webp"
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (!file) return;
                          setPreviewLogo(URL.createObjectURL(file));
                          uploadLogoMutation.mutate(file);
                        }}
                      />
                    </label>
                  </div>
                </div>

                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label="Company Name" icon={<Building2 className="h-4 w-4 text-slate-500" />}>
                    <input value={formData.business_name} onChange={(e) => setFormData((prev) => ({ ...prev, business_name: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" />
                  </Field>
                  <Field label="Tax ID / VAT (Optional)" icon={<FileText className="h-4 w-4 text-slate-500" />}>
                    <input value={formData.tax_id} onChange={(e) => setFormData((prev) => ({ ...prev, tax_id: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" placeholder="XX-XXXXXXX" />
                  </Field>
                </div>

                <Field label="Business Address" icon={<MapPin className="h-4 w-4 text-slate-500" />}>
                  <input value={formData.address} onChange={(e) => setFormData((prev) => ({ ...prev, address: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" placeholder="123 Arbor Way, Suite 100" />
                </Field>

                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label="Phone Number" icon={<Phone className="h-4 w-4 text-slate-500" />}>
                    <input value={formData.phone} onChange={(e) => setFormData((prev) => ({ ...prev, phone: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" placeholder="+1 (555) 234-8899" />
                  </Field>
                  <Field label="Website (Optional)" icon={<Globe2 className="h-4 w-4 text-slate-500" />}>
                    <input value={formData.website} onChange={(e) => setFormData((prev) => ({ ...prev, website: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" placeholder="https://timberline.com" />
                  </Field>
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-8">
                <Header eyebrow="Step 3" title="Regional Settings" description="Choose your localization settings. These are inferred from your country but can be customized." />

                <div className="grid gap-5 sm:grid-cols-2">
                  <SearchableSelect
                    label="Country"
                    value={formData.country}
                    onChange={handleCountryChange}
                    options={supportedCountries.map((c) => {
                      const p = regionalProfiles[c];
                      return {
                        value: c,
                        label: c,
                        sublabel: p ? `${p.default_currency} • ${p.timezone}` : undefined,
                      };
                    })}
                  />
                  <SearchableSelect
                    label="Language"
                    value={formData.language}
                    onChange={(val) => setFormData((prev) => ({ ...prev, language: val }))}
                    options={supportedLanguages.map((l) => ({ value: l.value, label: l.label }))}
                  />
                  <SearchableSelect
                    label="Currency"
                    value={formData.currency}
                    onChange={(val) => setFormData((prev) => ({ ...prev, currency: val }))}
                    options={supportedCurrencies}
                  />
                  <SearchableSelect
                    label="Timezone"
                    value={formData.timezone}
                    onChange={(val) => setFormData((prev) => ({ ...prev, timezone: val }))}
                    options={supportedTimezones}
                  />
                  <SelectField label="Date Format" value={formData.date_format} onChange={(value) => setFormData((prev) => ({ ...prev, date_format: value }))} options={supportedDateFormats} />
                  <SelectField label="Measurement Units" value={formData.measurement_units} onChange={(value) => setFormData((prev) => ({ ...prev, measurement_units: value }))} options={supportedMeasurementUnits.map(u => u.value)} labels={Object.fromEntries(supportedMeasurementUnits.map(u => [u.value, u.label]))} />
                </div>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-8">
                <Header eyebrow="Step 4" title="Business Preferences" description="Help us tune ArborAI to your specific workflow." />

                <div className="grid gap-5 sm:grid-cols-2">
                  <SelectField 
                    label="Crew Size" 
                    value={formData.crew_size} 
                    onChange={(value) => setFormData((prev) => ({ ...prev, crew_size: value }))} 
                    options={['1-5', '6-15', '16-50', '51+']} 
                  />
                  <SelectField 
                    label="Typical Jobs" 
                    value={formData.typical_jobs} 
                    onChange={(value) => setFormData((prev) => ({ ...prev, typical_jobs: value }))} 
                    options={['Residential', 'Commercial', 'Municipal', 'Mixed']} 
                  />
                  <Field label="Working Hours" icon={<Clock className="h-4 w-4 text-slate-500" />}>
                    <input value={formData.working_hours} onChange={(e) => setFormData((prev) => ({ ...prev, working_hours: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none" placeholder="e.g. Mon-Fri 7AM-5PM" />
                  </Field>
                  <SelectField 
                    label="Notification Preferences" 
                    value={formData.notification_preferences} 
                    onChange={(value) => setFormData((prev) => ({ ...prev, notification_preferences: value }))} 
                    options={['email', 'sms', 'both', 'none']} 
                    labels={{'email': 'Email only', 'sms': 'SMS only', 'both': 'Email & SMS', 'none': 'None'}}
                  />
                </div>
              </div>
            )}

            {step === 5 && (
              <div className="space-y-8 text-center">
                <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-400">
                  <CheckCircle2 className="h-12 w-12" />
                </div>
                <div className="space-y-3">
                  <h2 className="text-4xl font-black">You’re all set!</h2>
                  <p className="text-lg leading-8 text-slate-300">
                    Your workspace is fully configured and ready for action.
                  </p>
                </div>

                <div className="mx-auto max-w-sm pt-6">
                  <button
                    type="button"
                    onClick={() => finishMutation.mutate()}
                    disabled={finishMutation.isPending}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-6 py-5 text-base font-extrabold text-slate-950 transition-all hover:bg-emerald-400 disabled:opacity-60"
                  >
                    {finishMutation.isPending ? 'Preparing Dashboard…' : 'Go to Dashboard'}
                    <ChevronRight className="h-5 w-5" />
                  </button>
                </div>
              </div>
            )}

            <div className="mt-10 flex items-center justify-between border-t border-white/10 pt-6">
              {step > 1 ? (
                <button
                  type="button"
                  onClick={() => setStep((current) => Math.max(1, current - 1) as Step)}
                  className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-white/10 disabled:opacity-40"
                >
                  Back
                </button>
              ) : (
                <div />
              )}

              {step < 5 && (
                <button
                  type="button"
                  onClick={() => setStep((current) => Math.min(5, current + 1) as Step)}
                  className="rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-slate-950 transition-colors hover:bg-slate-100"
                >
                  Continue
                </button>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

function Header({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return (
    <div className="space-y-2">
      <p className="text-xs font-semibold uppercase tracking-[0.26em] text-emerald-300">{eyebrow}</p>
      <h2 className="text-3xl font-black">{title}</h2>
      <p className="text-sm leading-6 text-slate-400">{description}</p>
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
      <label className="text-sm font-semibold text-slate-200">{label}</label>
      <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 focus-within:border-emerald-400/60">
        <select value={value} onChange={(e) => onChange(e.target.value)} className="w-full bg-transparent py-4 text-sm outline-none">
          <option value="" disabled>Select an option</option>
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
