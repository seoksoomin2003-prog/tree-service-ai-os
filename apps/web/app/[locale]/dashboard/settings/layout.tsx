"use client";

import React from 'react';
import { Link } from '@/i18n/routing';
import { usePathname } from '@/i18n/routing';
import { UserCircle, Building2, ShieldCheck, Key, Webhook, Users, Globe2 } from 'lucide-react';
import { useTranslations } from 'next-intl';
import { useAuth } from '@/components/providers/Providers';

export default function SettingsLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user } = useAuth();
  const t = useTranslations('SettingsNav');

  const isOwner = user?.role === 'Owner';
  const isAdmin = user?.role === 'Admin' || isOwner;

  const tabs = [
    { name: t('tab_profile'), href: '/dashboard/settings/profile', icon: UserCircle, show: true },
    { name: t('tab_security'), href: '/dashboard/settings/security', icon: ShieldCheck, show: true },
    { name: t('tab_company'), href: '/dashboard/settings/company', icon: Building2, show: isAdmin },
    { name: t('tab_regional'), href: '/dashboard/settings/regional', icon: Globe2, show: isAdmin },
    { name: t('tab_users'), href: '/dashboard/settings/users', icon: Users, show: isAdmin },
    { name: t('tab_api_keys'), href: '/dashboard/settings/apikeys', icon: Key, show: isAdmin },
    { name: t('tab_webhooks'), href: '/dashboard/settings/webhooks', icon: Webhook, show: isAdmin },
  ];

  const visibleTabs = tabs.filter(tab => tab.show);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-black tracking-tight text-white">{t('title')}</h1>
        <p className="text-gray-400">{t('subtitle')}</p>
      </div>

      <div className="border-b border-border">
        <nav className="-mb-px flex space-x-8 overflow-x-auto" aria-label={t('tabs_aria_label')}>
          {visibleTabs.map((tab) => {
            const isActive = pathname.startsWith(tab.href);
            const Icon = tab.icon;
            return (
              <Link
                key={tab.href}
                href={tab.href}
                className={`
                  group inline-flex items-center gap-2 py-4 px-1 border-b-2 font-medium text-sm whitespace-nowrap
                  ${isActive 
                    ? 'border-emerald-500 text-emerald-400' 
                    : 'border-transparent text-gray-400 hover:text-gray-300 hover:border-gray-300'
                  }
                `}
              >
                <Icon className={`w-5 h-5 ${isActive ? 'text-emerald-400' : 'text-gray-500 group-hover:text-gray-400'}`} />
                {tab.name}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="mt-6">
        {children}
      </div>
    </div>
  );
}
