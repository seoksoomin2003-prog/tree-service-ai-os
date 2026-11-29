import { Link } from '@/i18n/routing';
import { getTranslations } from 'next-intl/server';

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'FaqPage' });
  return {
    title: t('meta_title'),
    description: t('meta_description'),
  };
}

export default async function FAQPage() {
  const t = await getTranslations('FaqPage');

  const faqs = [
    { q: t('height_accuracy_question'), a: t('height_accuracy_answer') },
    { q: t('offline_use_question'), a: t('offline_use_answer') },
    { q: t('billing_cycle_question'), a: t('billing_cycle_answer') }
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

      <main className="max-w-3xl mx-auto px-6 py-20">
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-16">
          {t.rich('hero_title', { highlight: (chunks) => <span className="text-emerald-400">{chunks}</span> })}
        </h1>

        <div className="space-y-8">
          {faqs.map((faq, i) => (
            <div key={i} className="p-6 rounded-2xl bg-card border border-border">
              <h3 className="text-lg font-bold text-white mb-2">{faq.q}</h3>
              <p className="text-gray-400 text-sm leading-relaxed">{faq.a}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
