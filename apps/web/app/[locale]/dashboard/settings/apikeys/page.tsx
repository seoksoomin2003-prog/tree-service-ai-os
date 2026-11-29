"use client";

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslations } from 'next-intl';
import { apiClient } from '@/lib/api';
import { Copy, Key, Plus, Trash2 } from 'lucide-react';

export default function APIKeysPage() {
  const t = useTranslations('SettingsApiKeys');
  const queryClient = useQueryClient();
  const [newKeyName, setNewKeyName] = useState('');
  const [generatedKey, setGeneratedKey] = useState<string | null>(null);

  const { data: apiKeys = [], isLoading } = useQuery({
    queryKey: ['apiKeys'],
    queryFn: async () => {
      const res = await apiClient.get('/settings/api-keys');
      return res.data;
    }
  });

  const createKey = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/settings/api-keys', { name: newKeyName });
      return res.data;
    },
    onSuccess: (data) => {
      setGeneratedKey(data.key);
      setNewKeyName('');
      queryClient.invalidateQueries({ queryKey: ['apiKeys'] });
    }
  });

  const revokeKey = useMutation({
    mutationFn: async (keyId: string) => {
      await apiClient.delete(`/settings/api-keys/${keyId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apiKeys'] });
    }
  });

  return (
    <div className="space-y-8 max-w-5xl pb-16">
      <div className="bg-card border border-border p-6 rounded-2xl">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Key className="w-5 h-5 text-emerald-400" /> {t('title')}
        </h2>
        <p className="text-sm text-gray-400 mt-2">{t('description')}</p>
      </div>

      <div className="bg-card border border-border p-6 rounded-2xl space-y-4">
        <h3 className="font-bold text-white">{t('generate_title')}</h3>
        <div className="flex gap-4">
          <input
            type="text"
            value={newKeyName}
            onChange={(event) => setNewKeyName(event.target.value)}
            placeholder={t('key_name_placeholder')}
            className="flex-1 px-4 py-3 rounded-xl bg-background border border-border text-sm text-white"
          />
          <button
            onClick={() => createKey.mutate()}
            disabled={createKey.isPending || !newKeyName.trim()}
            className="px-6 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all disabled:opacity-50 flex items-center gap-2"
          >
            <Plus className="w-4 h-4" /> {t('generate')}
          </button>
        </div>

        {generatedKey && (
          <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/20 space-y-3">
            <p className="text-sm text-emerald-400 font-bold">{t('copy_notice')}</p>
            <div className="flex items-center gap-3">
              <code className="flex-1 px-4 py-3 rounded-xl bg-background border border-border text-sm text-white overflow-x-auto">
                {generatedKey}
              </code>
              <button
                onClick={() => navigator.clipboard.writeText(generatedKey)}
                className="px-4 py-3 bg-white/5 hover:bg-white/10 text-white rounded-xl border border-border transition-all flex items-center gap-2"
              >
                <Copy className="w-4 h-4" /> {t('copy')}
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="bg-card border border-border rounded-2xl overflow-hidden">
        <div className="p-6 border-b border-border">
          <h3 className="font-bold text-white">{t('active_keys_title')}</h3>
        </div>

        {isLoading ? (
          <div className="p-8 text-center text-gray-500">{t('loading')}</div>
        ) : apiKeys.length === 0 ? (
          <div className="p-8 text-center text-gray-500">{t('empty')}</div>
        ) : (
          <div className="divide-y divide-border">
            {apiKeys.map((key: any) => (
              <div key={key.id} className="p-6 flex items-center justify-between gap-4">
                <div>
                  <p className="font-bold text-white">{key.name}</p>
                  <p className="text-xs text-gray-500">{t('stored_securely', { idPrefix: key.id.substring(0, 8) })}</p>
                </div>
                <button
                  onClick={() => revokeKey.mutate(key.id)}
                  className="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 rounded-xl border border-red-500/20 transition-all flex items-center gap-2"
                >
                  <Trash2 className="w-4 h-4" /> {t('revoke')}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
