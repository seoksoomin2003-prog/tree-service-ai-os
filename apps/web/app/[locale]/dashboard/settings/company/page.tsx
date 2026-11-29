"use client";

import React, { useEffect, useState } from 'react';
import { Building2, Globe, MapPin, Phone, UploadCloud } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useTranslations } from 'next-intl';

import { apiClient } from '@/lib/api';

export default function CompanySettingsPage() {
  const t = useTranslations('SettingsCompany');
  const queryClient = useQueryClient();
  const [message, setMessage] = useState('');
  const [previewLogo, setPreviewLogo] = useState('');
  const [formData, setFormData] = useState({
    name: '',
    logo_url: '',
    address: '',
    phone: '',
    website: '',
  });

  const { isLoading } = useQuery({
    queryKey: ['company'],
    queryFn: async () => {
      const res = await apiClient.get('/company');
      setFormData({
        name: res.data.name || '',
        logo_url: res.data.logo_path || '',
        address: res.data.address || '',
        phone: res.data.phone || '',
        website: res.data.website || '',
      });
      setPreviewLogo(res.data.logo_url || '');
      return res.data;
    },
  });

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
  });

  const updateCompany = useMutation({
    mutationFn: async () => apiClient.put('/company', formData),
    onSuccess: async () => {
      setMessage(t('company_updated'));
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
      {message && (
        <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-300">
          {message}
        </div>
      )}

      <div className="rounded-3xl border border-border bg-card p-6">
        <div className="mb-6 space-y-1">
          <h2 className="text-xl font-bold text-white">{t('title')}</h2>
          <p className="text-sm text-gray-400">{t('description')}</p>
        </div>

        <div className="flex flex-col gap-8 md:flex-row">
          <div className="space-y-4">
            <div className="flex h-32 w-32 items-center justify-center overflow-hidden rounded-3xl border border-border bg-background">
              {previewLogo ? (
                <img src={previewLogo} alt={t('logo_alt')} className="h-full w-full object-contain p-3" />
              ) : (
                <Building2 className="h-10 w-10 text-gray-500" />
              )}
            </div>
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-2xl border border-border bg-background px-4 py-3 text-sm font-semibold text-white hover:bg-white/5">
              <UploadCloud className="h-4 w-4" />
              {uploadLogoMutation.isPending ? t('uploading') : t('upload_logo')}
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

          <div className="flex-1 space-y-5">
            <Field label={t('company_name_label')} icon={<Building2 className="h-4 w-4 text-gray-500" />}>
              <input value={formData.name} onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
            </Field>

            <Field label={t('business_address_label')} icon={<MapPin className="h-4 w-4 text-gray-500" />}>
              <input value={formData.address} onChange={(e) => setFormData((prev) => ({ ...prev, address: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
            </Field>

            <div className="grid gap-5 md:grid-cols-2">
              <Field label={t('phone_number_label')} icon={<Phone className="h-4 w-4 text-gray-500" />}>
                <input value={formData.phone} onChange={(e) => setFormData((prev) => ({ ...prev, phone: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" />
              </Field>
              <Field label={t('website_label')} icon={<Globe className="h-4 w-4 text-gray-500" />}>
                <input value={formData.website} onChange={(e) => setFormData((prev) => ({ ...prev, website: e.target.value }))} className="w-full bg-transparent px-3 py-4 text-sm outline-none text-white" placeholder="https://example.com" />
              </Field>
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          onClick={() => updateCompany.mutate()}
          disabled={updateCompany.isPending}
          className="rounded-2xl bg-emerald-500 px-6 py-3 text-sm font-extrabold text-black transition-all hover:bg-emerald-400 disabled:opacity-60"
        >
          {updateCompany.isPending ? t('saving') : t('save_company_settings')}
        </button>
      </div>
    </div>
  );
}

function Field({ label, icon, children }: { label: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <label className="text-xs font-bold uppercase tracking-wider text-gray-400">{label}</label>
      <div className="flex items-center rounded-2xl border border-border bg-background px-4 focus-within:border-emerald-500/50">
        {icon}
        {children}
      </div>
    </div>
  );
}
