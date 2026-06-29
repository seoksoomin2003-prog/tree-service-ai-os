"use client";

import React from 'react';
import { Link } from '@/i18n/routing';
import { usePathname } from '@/i18n/routing';
import { UserCircle, Building2, ShieldCheck, Key, Webhook, Users, Globe2 } from 'lucide-react';
import { useAuth } from '@/components/providers/Providers';

export default function SettingsLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user } = useAuth();

  const isOwner = user?.role === 'Owner';
  const isAdmin = user?.role === 'Admin' || isOwner;

  const tabs = [
    { name: 'Profile', href: '/dashboard/settings/profile', icon: UserCircle, show: true },
    { name: 'Security & MFA', href: '/dashboard/settings/security', icon: ShieldCheck, show: true },
    { name: 'Company Details', href: '/dashboard/settings/company', icon: Building2, show: isAdmin },
    { name: 'Regional', href: '/dashboard/settings/regional', icon: Globe2, show: isAdmin },
    { name: 'User Directory', href: '/dashboard/settings/users', icon: Users, show: isAdmin },
    { name: 'API Keys', href: '/dashboard/settings/apikeys', icon: Key, show: isAdmin },
    { name: 'Webhooks', href: '/dashboard/settings/webhooks', icon: Webhook, show: isAdmin },
  ];

  const visibleTabs = tabs.filter(tab => tab.show);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-black tracking-tight text-white">Platform Settings</h1>
        <p className="text-gray-400">Manage your profile, team, company configuration, and integrations.</p>
      </div>

      <div className="border-b border-border">
        <nav className="-mb-px flex space-x-8 overflow-x-auto" aria-label="Tabs">
          {visibleTabs.map((tab) => {
            const isActive = pathname.startsWith(tab.href);
            const Icon = tab.icon;
            return (
              <Link
                key={tab.name}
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
