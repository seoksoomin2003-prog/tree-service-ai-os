"use client";

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Link } from '@/i18n/routing';
import { useTranslations } from 'next-intl';
import { UserPlus, Search, Mail, Phone, MapPin, Loader2, ArrowRight } from 'lucide-react';

export default function CustomersPage() {
  const queryClient = useQueryClient();
  const t = useTranslations('Customers');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  const { data: customers, isLoading, isError } = useQuery({
    queryKey: ['customers'],
    queryFn: () => apiClient.get('/customers').then(res => res.data)
  });

  const createCustomer = useMutation({
    mutationFn: (newCust: any) => apiClient.post('/customers', newCust),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers'] });
      setName('');
      setEmail('');
      setPhone('');
      setAddress('');
    }
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !email) return;
    createCustomer.mutate({ name, email, phone, address });
  };

  const filteredCustomers = customers?.filter((customer: any) => 
    customer.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    customer.email.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-10 animate-fade-in max-w-6xl mx-auto">
      {/* Header */}
      <div className="border-b border-white/[0.06] pb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">{t('title')}</h1>
          <p className="text-muted text-sm mt-1">{t('subtitle')}</p>
        </div>
        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input 
            type="text"
            placeholder={t('search_placeholder')}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-lg bg-white/5 border border-white/[0.06] text-xs text-white focus:outline-none focus:border-emerald-500 transition-colors"
          />
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-8 items-start">
        {/* Customer list section */}
        <div className="lg:col-span-2 space-y-4">
          {isLoading ? (
            <div className="space-y-4">
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-28 rounded-2xl glass-panel animate-pulse" />
              ))}
            </div>
          ) : isError ? (
            <div className="p-6 rounded-2xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
              {t('load_error')}
            </div>
          ) : filteredCustomers?.length === 0 ? (
            <div className="p-12 rounded-2xl glass-panel text-center space-y-3">
              <p className="text-muted text-sm">{t('no_matches')}</p>
            </div>
          ) : (
            filteredCustomers?.map((customer: any) => (
              <Link href={`/dashboard/customers/${customer.id}`} key={customer.id} className="block">
                <div className="p-6 rounded-2xl glass-panel glass-panel-hover flex flex-col md:flex-row justify-between items-start md:items-center gap-6 group">
                  <div className="space-y-2">
                    <h3 className="font-bold text-lg text-white group-hover:text-emerald-400 transition-colors">{customer.name}</h3>
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted">
                      <span className="flex items-center gap-1"><Mail className="w-3.5 h-3.5 text-emerald-500/70" /> {customer.email}</span>
                      {customer.phone && <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5 text-emerald-500/70" /> {customer.phone}</span>}
                      {customer.address && <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5 text-emerald-500/70" /> {customer.address}</span>}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-muted font-mono shrink-0">
                    <span>{t('details')}</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform text-emerald-500" />
                  </div>
                </div>
              </Link>
            ))
          )}
        </div>

        {/* Customer creation form card */}
        <div className="glass-panel p-6 rounded-2xl space-y-6">
          <div className="flex items-center gap-2 border-b border-white/[0.06] pb-4">
            <UserPlus className="w-5 h-5 text-emerald-400" />
            <h3 className="font-bold text-white text-base">{t('new_account')}</h3>
          </div>
          <form onSubmit={handleCreate} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-muted font-bold">{t('contact_name')}</label>
              <input 
                type="text" 
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-background/50 border border-white/[0.08] focus:border-emerald-500/50 focus:outline-none text-sm text-white transition-colors"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-muted font-bold">{t('email_address')}</label>
              <input 
                type="email" 
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-background/50 border border-white/[0.08] focus:border-emerald-500/50 focus:outline-none text-sm text-white transition-colors"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-muted font-bold">{t('phone_number')}</label>
              <input 
                type="text" 
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-background/50 border border-white/[0.08] focus:border-emerald-500/50 focus:outline-none text-sm text-white transition-colors"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-muted font-bold">{t('address')}</label>
              <input 
                type="text" 
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-background/50 border border-white/[0.08] focus:border-emerald-500/50 focus:outline-none text-sm text-white transition-colors"
              />
            </div>
            <button 
              type="submit" 
              disabled={createCustomer.isPending}
              className="premium-btn-primary w-full py-2.5 flex items-center justify-center gap-2 mt-2"
            >
              {createCustomer.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-black" />
                  {t('saving')}
                </>
              ) : (
                t('add_customer')
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
