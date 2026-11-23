import { Link } from '@/i18n/routing';
import { getTranslations } from 'next-intl/server';
import { apiClient } from '@/lib/api';

export const metadata = {
  title: "ArborAI Pricing - Flexible Plans for Tree Service Fleets",
  description: "Transparent billing packages connected via Stripe. Select between Starter and Scale plans to automate your arborist workflows.",
};

export default async function PricingPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;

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
    <div className="bg-background text-foreground min-h-screen">
      <header className="border-b border-border px-6 py-4 flex justify-between items-center bg-card/50 backdrop-blur-md sticky top-0 z-50">
        <Link href="/" className="text-2xl font-black bg-gradient-to-r from-emerald-400 to-emerald-600 bg-clip-text text-transparent">
          ArborAI
        </Link>
        <Link href="/dashboard" className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white font-semibold transition-all">
          Console
        </Link>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-20 text-center">
        <h1 className="text-4xl md:text-5xl font-black tracking-tight mb-4">
          Transparent, <span className="text-emerald-400">Scale-Matched</span> Pricing
        </h1>
        <p className="text-gray-400 mb-16">Choose the perfect tier for your fleet. Connected with Stripe.</p>

        <div className="grid md:grid-cols-2 gap-8 text-left">
          <div className="p-8 rounded-2xl bg-card border border-border flex flex-col justify-between">
            <div>
              <h3 className="text-xl font-bold text-gray-300">Starter Fleet</h3>
              <p className="text-sm text-gray-400 mt-1">Best for owner-operators or single crews.</p>
              <div className="mt-6 flex items-baseline gap-1">
                <span className="text-4xl font-extrabold">{starterPrice}</span>
                <span className="text-gray-400">{period}</span>
              </div>
              <ul className="mt-6 space-y-3 text-sm text-gray-300">
                <li>✓ Up to 3 active crews</li>
                <li>✓ Standard drag-and-drop calendar</li>
                <li>✓ 50 AI visual assessment runs/mo</li>
              </ul>
            </div>
            <Link href="/dashboard" className="mt-8 block w-full text-center py-3 bg-white/10 hover:bg-white/20 rounded-xl text-white font-semibold transition-all">
              Start Free Trial
            </Link>
          </div>

          <div className="p-8 rounded-2xl bg-gradient-to-br from-card to-emerald-950/25 border-2 border-emerald-500/50 flex flex-col justify-between relative shadow-xl shadow-emerald-950/50">
            <span className="absolute -top-3 right-4 bg-emerald-500 text-black font-extrabold text-[10px] px-3 py-1 rounded-full uppercase tracking-wider">
              Recommended
            </span>
            <div>
              <h3 className="text-xl font-bold text-white">Scale Engine</h3>
              <p className="text-sm text-emerald-300 mt-1">For growing multi-tenant companies.</p>
              <div className="mt-6 flex items-baseline gap-1">
                <span className="text-4xl font-extrabold">{scalePrice}</span>
                <span className="text-gray-400">{period}</span>
              </div>
              <ul className="mt-6 space-y-3 text-sm text-gray-300">
                <li>✓ Unlimited crews & dispatches</li>
                <li>✓ Premium VLM canopy height metrics</li>
                <li>✓ Dynamic powerline safety boundary alerts</li>
                <li>✓ Stripe customer portal connection</li>
              </ul>
            </div>
            <Link href="/dashboard" className="mt-8 block w-full text-center py-3 bg-emerald-500 hover:bg-emerald-600 rounded-xl text-white font-bold transition-all shadow-md shadow-emerald-500/25">
              Go Pro
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
