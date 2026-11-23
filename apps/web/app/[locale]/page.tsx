import { Link } from '@/i18n/routing';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';
import { getTranslations } from 'next-intl/server';
import { Sparkles, ArrowRight, ShieldCheck, Zap, BarChart3, RefreshCw, Smartphone } from 'lucide-react';
import { apiClient } from '@/lib/api';

export default async function LandingPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations('LandingPage');

  let starterPrice = '$149.00';
  let scalePrice = '$349.00';
  let period = '/month';

  try {
    const res = await apiClient.get(`/billing/pricing?locale=${locale}`);
    const starterPlan = res.data.find((p: any) => p.plan_id === 'starter');
    const scalePlan = res.data.find((p: any) => p.plan_id === 'scale');
    if (starterPlan) {
      starterPrice = starterPlan.localized_price;
      period = starterPlan.billing_period;
    }
    if (scalePlan) {
      scalePrice = scalePlan.localized_price;
    }
  } catch (e) {
    console.error("Failed to fetch pricing from API:", e);
  }

  return (
    <div className="flex flex-col min-h-screen bg-background text-foreground animate-fade-in">
      {/* Background decoration */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-emerald-500/10 via-background to-transparent -z-10 h-[600px] pointer-events-none" />

      {/* Header */}
      <header className="border-b border-white/[0.06] px-6 py-4 flex justify-between items-center bg-background/50 backdrop-blur-xl sticky top-0 z-50 transition-all">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center shadow-lg shadow-emerald-500/20">
            <span className="text-black font-black text-lg">A</span>
          </div>
          <Link href="/" className="text-xl font-bold tracking-tight text-white hover:opacity-90 transition-opacity">
            ArborAI
          </Link>
        </div>
        
        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-muted">
          <Link href="/features" className="hover:text-white transition-colors">{t('nav.features')}</Link>
          <Link href="/pricing" className="hover:text-white transition-colors">{t('nav.pricing')}</Link>
          <Link href="/solutions" className="hover:text-white transition-colors">{t('nav.solutions')}</Link>
          <Link href="/compare" className="hover:text-white transition-colors">{t('nav.compare')}</Link>
        </nav>

        <nav className="flex items-center gap-4">
          <LanguageSwitcher />
          <Link href="/auth/login" className="hidden md:block text-sm font-semibold text-muted hover:text-white transition-colors">
            {t('nav.login')}
          </Link>
          <Link href="/dashboard" className="premium-btn-primary">
            {t('nav.console')}
          </Link>
        </nav>
      </header>

      {/* Hero Section */}
      <main className="flex-grow flex flex-col justify-center items-center px-6 py-24 text-center max-w-5xl mx-auto z-10">
        <div className="inline-flex items-center gap-2 text-xs uppercase tracking-wider text-emerald-400 font-bold mb-6 px-4 py-1.5 bg-emerald-500/10 rounded-full border border-emerald-500/20">
          <Sparkles className="w-3.5 h-3.5" />
          {t('hero.badge')}
        </div>

        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight leading-[1.1] mb-8 max-w-4xl">
          {t('hero.titlePrefix')}{' '}
          <span className="bg-gradient-to-r from-emerald-400 via-teal-300 to-emerald-500 bg-clip-text text-transparent">
            {t('hero.titleHighlight')}
          </span>
        </h1>

        <p className="text-lg md:text-xl text-muted mb-10 max-w-3xl leading-relaxed">
          {t('hero.description')}
        </p>

        <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
          <Link href="/auth/register" className="premium-btn-primary px-8 py-4 text-base flex items-center gap-2">
            {t('hero.cta')} <ArrowRight className="w-5 h-5" />
          </Link>
          <Link href="/auth/login" className="premium-btn-secondary px-8 py-4 text-base">
            Request Demo
          </Link>
        </div>

        {/* Feature Grid - Visual Redesign */}
        <section className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 w-full mt-32 text-left">
          <div className="p-6 rounded-2xl glass-panel glass-panel-hover">
            <div className="w-10 h-10 rounded-lg bg-emerald-500/10 flex items-center justify-center text-emerald-400 mb-4 border border-emerald-500/20">
              <Zap className="w-5 h-5" />
            </div>
            <h4 className="text-lg font-bold text-white mb-2">Automated Dispatch</h4>
            <p className="text-sm text-muted">Intelligent crew assignment, real-time routing optimization, and drag-and-drop calendars built for scale.</p>
          </div>

          <div className="p-6 rounded-2xl glass-panel glass-panel-hover">
            <div className="w-10 h-10 rounded-lg bg-teal-500/10 flex items-center justify-center text-teal-400 mb-4 border border-teal-500/20">
              <BarChart3 className="w-5 h-5" />
            </div>
            <h4 className="text-lg font-bold text-white mb-2">AI Visual Estimates</h4>
            <p className="text-sm text-muted">Leverage advanced vision models to inspect trees, detect potential safety hazards, and calculate job complexity instantly.</p>
          </div>

          <div className="p-6 rounded-2xl glass-panel glass-panel-hover">
            <div className="w-10 h-10 rounded-lg bg-emerald-500/10 flex items-center justify-center text-emerald-400 mb-4 border border-emerald-500/20">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h4 className="text-lg font-bold text-white mb-2">Multi-Tenant Isolation</h4>
            <p className="text-sm text-muted">Secure enterprise architecture isolating resource scopes, audit logging, role permissions, and billing cycles.</p>
          </div>
        </section>

        {/* Pricing Matrix */}
        <section className="w-full mt-32 border-t border-white/[0.06] pt-24">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <h2 className="text-3xl md:text-4xl font-extrabold mb-4 text-white">{t('pricing.title')}</h2>
            <p className="text-muted leading-relaxed">{t('pricing.subtitle')}</p>
          </div>

          <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto text-left">
            {/* Starter Plan */}
            <div className="p-8 rounded-2xl glass-panel glass-panel-hover flex flex-col justify-between relative overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-b from-white/[0.01] to-transparent pointer-events-none" />
              <div>
                <h3 className="text-xl font-bold text-white">{t('pricing.starter.name')}</h3>
                <p className="text-sm text-muted mt-2">{t('pricing.starter.description')}</p>
                <div className="mt-8 flex items-baseline gap-1">
                  <span className="text-5xl font-black text-white">{starterPrice}</span>
                  <span className="text-muted">{period}</span>
                </div>
                <div className="w-full h-px bg-white/[0.06] my-6" />
                <ul className="space-y-4 text-sm text-gray-300">
                  <li className="flex items-center gap-3">{t('pricing.starter.feature1')}</li>
                  <li className="flex items-center gap-3">{t('pricing.starter.feature2')}</li>
                  <li className="flex items-center gap-3">{t('pricing.starter.feature3')}</li>
                </ul>
              </div>
              <Link href="/auth/register" className="mt-10 block w-full text-center py-3 bg-white/5 hover:bg-white/10 border border-white/[0.08] hover:border-white/[0.15] rounded-xl text-white font-semibold transition-all">
                {t('pricing.starter.cta')}
              </Link>
            </div>
            
            {/* Scale Plan */}
            <div className="p-8 rounded-2xl bg-gradient-to-br from-card to-emerald-950/20 border-2 border-emerald-500/30 flex flex-col justify-between relative shadow-xl shadow-emerald-950/30 overflow-hidden group">
              <span className="absolute -top-3 right-6 bg-emerald-500 text-black font-extrabold text-[10px] px-3.5 py-1 rounded-full uppercase tracking-wider shadow-lg shadow-emerald-500/25">
                {t('pricing.scale.badge')}
              </span>
              <div>
                <h3 className="text-xl font-bold text-white">{t('pricing.scale.name')}</h3>
                <p className="text-sm text-emerald-300 mt-2">{t('pricing.scale.description')}</p>
                <div className="mt-8 flex items-baseline gap-1">
                  <span className="text-5xl font-black text-white">{scalePrice}</span>
                  <span className="text-muted">{period}</span>
                </div>
                <div className="w-full h-px bg-emerald-500/10 my-6" />
                <ul className="space-y-4 text-sm text-gray-300">
                  <li className="flex items-center gap-3">{t('pricing.scale.feature1')}</li>
                  <li className="flex items-center gap-3">{t('pricing.scale.feature2')}</li>
                  <li className="flex items-center gap-3">{t('pricing.scale.feature3')}</li>
                  <li className="flex items-center gap-3">{t('pricing.scale.feature4')}</li>
                </ul>
              </div>
              <Link href="/auth/register" className="mt-10 block w-full text-center py-3 bg-emerald-500 hover:bg-emerald-400 rounded-xl text-black font-bold transition-all shadow-lg hover:shadow-emerald-500/30">
                {t('pricing.scale.cta')}
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-white/[0.06] py-16 px-6 mt-32 bg-background/80 backdrop-blur-md">
        <div className="max-w-6xl mx-auto grid grid-cols-2 md:grid-cols-4 gap-8">
          <div>
            <h4 className="text-white font-bold mb-4 text-sm uppercase tracking-wider">{t('footer.product')}</h4>
            <ul className="space-y-3 text-sm text-muted">
              <li><Link href="/features" className="hover:text-white transition-colors">{t('nav.features')}</Link></li>
              <li><Link href="/pricing" className="hover:text-white transition-colors">{t('nav.pricing')}</Link></li>
              <li><Link href="/solutions" className="hover:text-white transition-colors">{t('footer.treeCareSolutions')}</Link></li>
              <li><Link href="/compare" className="hover:text-white transition-colors">{t('footer.compareAlternatives')}</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-white font-bold mb-4 text-sm uppercase tracking-wider">{t('footer.support')}</h4>
            <ul className="space-y-3 text-sm text-muted">
              <li><Link href="/faq" className="hover:text-white transition-colors">{t('footer.faq')}</Link></li>
              <li><Link href="/contact" className="hover:text-white transition-colors">{t('footer.contact')}</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-white font-bold mb-4 text-sm uppercase tracking-wider">{t('footer.legal')}</h4>
            <ul className="space-y-3 text-sm text-muted">
              <li><Link href="/terms" className="hover:text-white transition-colors">{t('footer.terms')}</Link></li>
              <li><Link href="/privacy" className="hover:text-white transition-colors">{t('footer.privacy')}</Link></li>
              <li><Link href="/cookies" className="hover:text-white transition-colors">{t('footer.cookies')}</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-white font-bold mb-4 text-sm uppercase tracking-wider">ArborAI</h4>
            <p className="text-sm text-muted leading-relaxed">
              {t('footer.description')}
            </p>
          </div>
        </div>
        <div className="max-w-6xl mx-auto mt-16 pt-8 border-t border-white/[0.06] text-center text-xs text-muted">
          © {new Date().getFullYear()} ArborAI Inc. All rights reserved. Built for 10k+ enterprise tenants.
        </div>
      </footer>
    </div>
  );
}
