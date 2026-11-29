"use client";

import { Link } from '@/i18n/routing';
import { usePathname, useRouter } from '@/i18n/routing';
import { LayoutDashboard, CalendarRange, BrainCircuit, Users, CreditCard, LogOut, FileText, UserCog } from 'lucide-react';
import { useAuth } from '@/components/providers/Providers';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';
import { useEffect } from 'react';
import { useTranslations, useLocale } from 'next-intl';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const t = useTranslations('Navigation');
  const dashboardT = useTranslations('Dashboard');
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout, isLoading } = useAuth();

  useEffect(() => {
    if (!isLoading && !user) {
      router.push('/auth/login');
    }
  }, [isLoading, user, router]);

  useEffect(() => {
    if (!isLoading && user && !user.onboardingComplete) {
      router.push('/onboarding');
    }
  }, [isLoading, user, router]);

  const roleLabels: Record<string, string> = {
    Owner: dashboardT('role_owner'),
    Admin: dashboardT('role_admin'),
    Manager: dashboardT('role_manager'),
    Technician: dashboardT('role_technician')
  };

  const allLinks = [
    { name: t('dashboard'), href: "/dashboard", icon: LayoutDashboard, roles: ["Owner", "Admin", "Manager", "Technician"], exact: true },
    { name: t('jobs'), href: "/dashboard/jobs", icon: CalendarRange, roles: ["Owner", "Admin", "Manager"] },
    { name: t('customers'), href: "/dashboard/customers", icon: Users, roles: ["Owner", "Admin", "Manager"] },
    { name: t('quotes'), href: "/dashboard/quotes", icon: FileText, roles: ["Owner", "Admin", "Manager"] },
    { name: t('billing'), href: "/dashboard/billing", icon: CreditCard, roles: ["Owner"] },
    { name: t('settings'), href: "/dashboard/settings/profile", icon: UserCog, roles: ["Owner", "Admin"] },
    { name: dashboardT('ai_simulator'), href: "/dashboard/ai", icon: BrainCircuit, roles: ["Owner", "Admin", "Manager"] },
  ];

  const allowedLinks = allLinks.filter(link => user && link.roles.includes(user.role));

  useEffect(() => {
    if (!isLoading && user) {
      const currentRoute = allLinks.find(link => link.exact ? pathname === link.href : pathname.startsWith(link.href));
      if (currentRoute && !currentRoute.roles.includes(user.role)) {
        router.push('/dashboard');
      }
    }
  }, [isLoading, user, pathname, router]);

  const locale = useLocale();
  const borderClass = locale === 'ar-SA' ? 'border-l' : 'border-r';

  if (isLoading || !user) {
    return <div className="min-h-screen flex items-center justify-center bg-background text-emerald-400 font-bold">{dashboardT('loading_secure_portal')}</div>;
  }

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Sidebar navigation */}
      <aside className={`w-64 ${borderClass} border-border bg-card flex flex-col justify-between py-6`}>
        <div>
          <div className="px-6 mb-8 flex items-center gap-2">
            <span className="text-2xl font-black bg-gradient-to-r from-emerald-400 to-emerald-600 bg-clip-text text-transparent">
              ArborAI
            </span>
          </div>
          <nav className="space-y-1 px-4">
            {allowedLinks.map((link) => {
              const Icon = link.icon;
              const isActive = pathname === link.href;
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`flex items-center gap-3 px-4 py-3 rounded-xl font-semibold text-sm transition-all ${
                    isActive
                      ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                      : "text-gray-400 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {link.name}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="px-6 border-t border-border pt-6 space-y-4">
          <LanguageSwitcher position="up" />
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center font-bold text-emerald-400 shrink-0">
                {user.email.charAt(0).toUpperCase()}
              </div>
              <div className="overflow-hidden">
                <p className="text-xs font-bold truncate" title={user.email}>{user.email}</p>
                <p className="text-[10px] text-gray-500 truncate">{roleLabels[user.role] ?? user.role}</p>
              </div>
            </div>
            <button onClick={logout} className="p-2 text-gray-500 hover:text-red-400 transition-colors">
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content display area */}
      <main className="flex-1 p-8 overflow-y-auto">
        {children}
      </main>
    </div>
  );
}
