"use client";

import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { FileText, CheckCircle, Mail, Clock } from 'lucide-react';

export default function QuotesPage() {
  const queryClient = useQueryClient();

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

  if (isLoading) {
    return <div className="p-8 text-white">Loading quotes...</div>;
  }

  return (
    <div className="p-8 max-w-6xl mx-auto text-white">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-black text-emerald-400">Quotes & Estimates</h1>
          <p className="text-gray-400">Manage pending estimates and convert them into jobs.</p>
        </div>
      </div>

      {quotes.length === 0 ? (
        <div className="text-center p-12 bg-card rounded-2xl border border-border border-dashed">
          <FileText className="w-12 h-12 text-gray-500 mx-auto mb-4" />
          <p className="text-gray-400">No quotes generated yet.</p>
          <p className="text-sm text-gray-500 mt-2">Run an AI Risk Assessment to generate a new quote.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {quotes.map((quote: any) => (
            <div key={quote.id} className="bg-card border border-border rounded-2xl p-6 shadow-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm text-gray-400">Job ID: {quote.job_id}</div>
                  <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${quote.status === 'draft' ? 'bg-yellow-500/10 text-yellow-500' : 'bg-emerald-500/10 text-emerald-500'}`}>
                    {quote.status}
                  </span>
                </div>
                
                <div className="space-y-2 mb-6 border-b border-border pb-4">
                  <div className="flex justify-between">
                    <span className="text-gray-400">Base Cost</span>
                    <span className="font-medium">${quote.base_cost}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">Hazard Premium</span>
                    <span className="font-medium text-orange-400">+${quote.hazard_premium}</span>
                  </div>
                  <div className="flex justify-between text-lg font-bold mt-2 pt-2 border-t border-border">
                    <span className="text-white">Total</span>
                    <span className="text-emerald-400">${quote.total_estimated}</span>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <button 
                  onClick={() => generatePdf.mutate(quote.id)}
                  disabled={generatePdf.isPending}
                  className="flex items-center justify-center gap-2 py-3 bg-blue-500/10 text-blue-400 hover:bg-blue-500/20 font-bold rounded-xl transition-all text-sm disabled:opacity-50"
                >
                  <FileText className="w-4 h-4" /> {quote.pdf_url ? 'Regenerate PDF' : 'Generate PDF'}
                </button>
                
                {quote.status !== 'approved' && (
                  <button 
                    onClick={() => convertToJob.mutate(quote.id)}
                    disabled={convertToJob.isPending}
                    className="flex items-center justify-center gap-2 py-3 bg-emerald-500/10 text-emerald-400 hover:bg-emerald-500/20 font-bold rounded-xl transition-all text-sm disabled:opacity-50"
                  >
                    <CheckCircle className="w-4 h-4" /> Convert to Job
                  </button>
                )}

                {quote.pdf_url && (
                  <button className="col-span-2 flex items-center justify-center gap-2 py-3 bg-border/50 hover:bg-border text-gray-300 font-bold rounded-xl transition-all text-sm">
                    <Mail className="w-4 h-4" /> Email Quote to Client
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
