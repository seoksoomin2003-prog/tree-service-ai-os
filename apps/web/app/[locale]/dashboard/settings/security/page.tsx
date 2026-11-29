"use client";

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslations } from 'next-intl';
import { apiClient } from '@/lib/api';
import { CheckCircle2, Shield, ShieldAlert, Smartphone } from 'lucide-react';

export default function SecuritySettingsPage() {
  const t = useTranslations('SettingsSecurity');
  const queryClient = useQueryClient();
  const [setupStep, setSetupStep] = useState<'idle' | 'qr' | 'backup'>('idle');
  const [qrCodeUrl, setQrCodeUrl] = useState('');
  const [backupCodes, setBackupCodes] = useState<string[]>([]);
  const [secret, setSecret] = useState('');
  const [verificationCode, setVerificationCode] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const { data: profile } = useQuery({
    queryKey: ['profile'],
    queryFn: async () => {
      const res = await apiClient.get('/users/me');
      return res.data;
    }
  });

  const setupMfa = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/mfa/setup');
      return res.data;
    },
    onSuccess: (data) => {
      setSecret(data.secret);
      setQrCodeUrl(data.qr_code);
      setSetupStep('qr');
      setError('');
    }
  });

  const verifyMfa = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/mfa/verify', { code: verificationCode });
      return res.data;
    },
    onSuccess: (data) => {
      setBackupCodes(data.backup_codes);
      setSetupStep('backup');
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      setError('');
    },
    onError: () => setError(t('invalid_verification_code'))
  });

  const disableMfa = useMutation({
    mutationFn: async () => apiClient.post('/mfa/disable', { code: verificationCode }),
    onSuccess: () => {
      setMessage(t('mfa_disabled'));
      setVerificationCode('');
      setSetupStep('idle');
      queryClient.invalidateQueries({ queryKey: ['profile'] });
    },
    onError: () => setError(t('invalid_disable_code'))
  });

  const isMfaEnabled = Boolean(profile?.mfa_enabled);

  return (
    <div className="space-y-8 max-w-4xl pb-16">
      {message && <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-bold">{message}</div>}
      {error && <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 font-bold">{error}</div>}

      <div className="bg-card border border-border rounded-2xl p-6 space-y-6">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Shield className="w-6 h-6 text-emerald-400" /> {t('title')}
          </h2>
          <p className="text-gray-400 text-sm mt-2">{t('description')}</p>
        </div>

        {!isMfaEnabled && setupStep === 'idle' && (
          <button onClick={() => setupMfa.mutate()} disabled={setupMfa.isPending} className="px-6 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all flex items-center gap-2 disabled:opacity-50">
            <Smartphone className="w-5 h-5" /> {t('enable_2fa')}
          </button>
        )}

        {isMfaEnabled && (
          <div className="space-y-4 p-6 bg-red-500/5 border border-red-500/10 rounded-xl">
            <h3 className="font-bold text-white">{t('disable_2fa')}</h3>
            <div className="flex gap-4">
              <input value={verificationCode} onChange={(event) => setVerificationCode(event.target.value)} placeholder="000000" className="w-32 px-4 py-3 rounded-xl bg-background border border-border text-center font-mono text-white" />
              <button onClick={() => disableMfa.mutate()} disabled={disableMfa.isPending || verificationCode.length < 6} className="px-6 py-3 bg-red-500/10 hover:bg-red-500/20 text-red-400 font-extrabold rounded-xl border border-red-500/20 transition-all disabled:opacity-50">
                {t('disable_2fa')}
              </button>
            </div>
          </div>
        )}
      </div>

      {setupStep === 'qr' && (
        <div className="bg-card border border-border rounded-2xl p-6 border-l-4 border-l-emerald-500 space-y-6">
          <h2 className="text-xl font-bold text-white">{t('verify_title')}</h2>
          <div className="flex flex-col md:flex-row gap-8">
            <div className="w-48 h-48 bg-white p-2 rounded-xl">{qrCodeUrl && <img src={qrCodeUrl} alt={t('qr_code_alt')} className="w-full h-full" />}</div>
            <div className="space-y-4">
              <div className="p-3 bg-background border border-border rounded-lg">
                <p className="text-xs text-gray-500 uppercase font-bold mb-1">{t('manual_setup_key')}</p>
                <code className="text-emerald-400 font-mono">{secret}</code>
              </div>
              <div className="flex gap-4">
                <input value={verificationCode} onChange={(event) => setVerificationCode(event.target.value)} placeholder="000000" className="w-32 px-4 py-3 rounded-xl bg-background border border-border text-center font-mono text-white" />
                <button onClick={() => verifyMfa.mutate()} disabled={verifyMfa.isPending || verificationCode.length < 6} className="px-6 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50">
                  {t('verify_and_enable')}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {setupStep === 'backup' && (
        <div className="bg-card border border-border rounded-2xl p-6 border-l-4 border-l-blue-500 space-y-6">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="w-8 h-8 text-emerald-400" />
            <h2 className="text-xl font-bold text-white">{t('enabled_title')}</h2>
          </div>
          <div className="p-4 bg-yellow-500/10 border border-yellow-500/20 rounded-xl flex gap-3 text-yellow-500">
            <ShieldAlert className="w-6 h-6 flex-shrink-0" />
            <p className="text-sm">{t('backup_codes_notice')}</p>
          </div>
          <div className="grid grid-cols-2 gap-4 p-6 bg-background border border-border rounded-xl">
            {backupCodes.map((code) => (
              <div key={code} className="font-mono text-emerald-400 text-lg tracking-widest">{code}</div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
