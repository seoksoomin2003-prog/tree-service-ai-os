import { Link } from '@/i18n/routing';
import { getTranslations } from 'next-intl/server';

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'FeaturesPage' });
  return {
    title: t('meta_title'),
    description: t('meta_description'),
  };
}

export default async function FeaturesPage() {
  const t = await getTranslations('FeaturesPage');

  const features = [
    { title: t('feature_vlm_ingestion_title'), desc: t('feature_vlm_ingestion_description') },
    { title: t('feature_crew_dispatcher_title'), desc: t('feature_crew_dispatcher_description') },
    { title: t('feature_stripe_billing_title'), desc: t('feature_stripe_billing_description') },
    { title: t('feature_safety_overlay_title'), desc: t('feature_safety_overlay_description') }
  ];

  return (
    <div className="bg-background text-foreground min-h-screen">
      <header className="border-b border-border px-6 py-4 flex justify-between items-center bg-card/50 backdrop-blur-md sticky top-0 z-50">
        <Link href="/" className="text-2xl font-black bg-gradient-to-r from-emerald-400 to-emerald-600 bg-clip-text text-transparent">
          ArborAI
        </Link>
        <Link href="/dashboard" className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white font-semibold transition-all">
          {t('console')}
        </Link>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-20">
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-12">
          {t.rich('hero_title', { highlight: (chunks) => <span className="text-emerald-400">{chunks}</span> })}
        </h1>

        <div className="grid md:grid-cols-2 gap-8">
          {features.map((f, i) => (
            <div key={i} className="p-8 rounded-2xl bg-card border border-border transition-all hover:border-emerald-500/40">
              <h3 className="text-xl font-bold mb-2 text-white">{f.title}</h3>
              <p className="text-gray-400 text-sm leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>

        <div className="mt-16 text-center">
          <Link href="/contact" className="px-8 py-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold transition-all">
            {t('cta_book_demo')}
          </Link>
        </div>
      </main>
    </div>
  );
}
