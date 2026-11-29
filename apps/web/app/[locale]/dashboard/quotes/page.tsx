"use client";

import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { FileText, CheckCircle, Mail } from 'lucide-react';
import { formatCurrency } from '@/lib/locale';
import { useLocaleSettings } from '@/components/providers/LocaleProvider';
import { useTranslations } from 'next-intl';

export default function QuotesPage() {
  const queryClient = useQueryClient();
  const { locale: tenantLocale, currency: tenantCurrency } = useLocaleSettings();
  const t = useTranslations('Quotes');

  const { data: quotes = [], isLoading } = useQuery({
    queryKey: ['quotes'],
    queryFn: async () => {
      const res = await apiClient.get('/quotes');
      return res.data;
    }
  });

  const generatePdf = useMutation({
    mutationFn: async (quoteId: string) => {
      const res = await apiClient.post(`/quotes/${quoteId}/generate_pdf`);
      return res.data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['quotes'] })
  });

  const convertToJob = useMutation({
    mutationFn: async (quoteId: string) => {
      const res = await apiClient.post(`/quotes/${quoteId}/convert`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['quotes'] });
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
    }
  });

  const statusLabels: Record<string, string> = {
    draft: t('status_draft'),
    pending: t('status_pending'),
    approved: t('status_approved'),
    rejected: t('status_rejected')
  };

  if (isLoading) {
    return <div className="p-8 text-white">{t('loading')}</div>;
  }

  return (
    <div className="p-8 max-w-6xl mx-auto text-white">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-black text-emerald-400">{t('title')}</h1>
          <p className="text-gray-400">{t('subtitle')}</p>
        </div>
      </div>

      {quotes.length === 0 ? (
        <div className="text-center p-12 bg-card rounded-2xl border border-border border-dashed">
          <FileText className="w-12 h-12 text-gray-500 mx-auto mb-4" />
          <p className="text-gray-400">{t('noQuotes')}</p>
          <p className="text-sm text-gray-500 mt-2">{t('runRisk')}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {quotes.map((quote: any) => (
            <div key={quote.id} className="bg-card border border-border rounded-2xl p-6 shadow-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm text-gray-400">
                    <div>{t('jobId')}: {quote.job_id}</div>
                    {quote.ai_confidence !== null && quote.ai_confidence !== undefined && (
                      <div className="text-[10px] text-gray-500 mt-1 font-mono">{t('ai_confidence', { percent: Math.round(quote.ai_confidence * 100), version: quote.pricing_version || 'V2' })}</div>
                    )}
                  </div>
                  <div className="flex flex-col items-end gap-1.5">
                    <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${quote.status === 'approved' ? 'bg-emerald-500/10 text-emerald-500' : 'bg-yellow-500/10 text-yellow-500'}`}>
                      {statusLabels[quote.status] ?? quote.status}
                    </span>
                    {quote.requires_human_review && (
                      <span className={`px-2 py-0.5 rounded text-[9px] font-mono font-bold uppercase tracking-wider ${!quote.is_approved ? 'bg-red-500/10 border border-red-500/30 text-red-400' : 'bg-amber-500/10 border border-amber-500/30 text-amber-400'}`}>
                        {!quote.is_approved ? t('review_locked') : t('review_recommended')}
                      </span>
                    )}
                  </div>
                </div>
                
                <div className="space-y-2 mb-6 border-b border-border pb-4">
                  <div className="flex justify-between">
                    <span className="text-gray-400">{t('baseCost')}</span>
                    <span className="font-medium">{formatCurrency(quote.base_cost, tenantLocale, tenantCurrency)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">{t('hazardPremium')}</span>
                    <span className="font-medium text-orange-400">+{formatCurrency(quote.hazard_premium, tenantLocale, tenantCurrency)}</span>
                  </div>
                  <div className="flex justify-between text-lg font-bold mt-2 pt-2 border-t border-border">
                    <span className="text-white">{t('total')}</span>
                    <span className="text-emerald-400">{formatCurrency(quote.total_estimated, tenantLocale, tenantCurrency)}</span>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <button 
                  onClick={() => generatePdf.mutate(quote.id)}
                  disabled={generatePdf.isPending}
                  className="flex items-center justify-center gap-2 py-3 bg-blue-500/10 text-blue-400 hover:bg-blue-500/20 font-bold rounded-xl transition-all text-sm disabled:opacity-50"
                >
                  <FileText className="w-4 h-4" /> {quote.pdf_url ? t('regeneratePdf') : t('generatePdf')}
                </button>
                
                {quote.status !== 'approved' && (
                  <button 
                    onClick={() => convertToJob.mutate(quote.id)}
                    disabled={convertToJob.isPending}
                    className="flex items-center justify-center gap-2 py-3 bg-emerald-500/10 text-emerald-400 hover:bg-emerald-500/20 font-bold rounded-xl transition-all text-sm disabled:opacity-50"
                  >
                    <CheckCircle className="w-4 h-4" /> {quote.requires_human_review ? t('review_and_approve') : t('convertToJob')}
                  </button>
                )}

                {quote.pdf_url && (
                  <button className="col-span-2 flex items-center justify-center gap-2 py-3 bg-border/50 hover:bg-border text-gray-300 font-bold rounded-xl transition-all text-sm">
                    <Mail className="w-4 h-4" /> {t('emailQuote')}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
