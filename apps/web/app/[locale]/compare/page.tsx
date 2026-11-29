import { Link } from '@/i18n/routing';
import { getTranslations } from 'next-intl/server';

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'ComparePage' });
  return {
    title: t('meta_title'),
    description: t('meta_description'),
  };
}

export default async function ComparePage() {
  const t = await getTranslations('ComparePage');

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
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-4">
          {t.rich('hero_title', { highlight: (chunks) => <span className="text-emerald-400">{chunks}</span> })}
        </h1>
        <p className="text-gray-400 text-center mb-16">{t('hero_subtitle')}</p>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border bg-card/50">
                <th className="p-4 font-bold text-gray-300">{t('column_feature')}</th>
                <th className="p-4 font-bold text-emerald-400">ArborAI</th>
                <th className="p-4 font-bold text-gray-400">SingleOps</th>
                <th className="p-4 font-bold text-gray-400">Arborgold</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">{t('row_ai_estimation_feature')}</td>
                <td className="p-4 text-emerald-400 font-bold">{t('row_ai_estimation_arborai')}</td>
                <td className="p-4 text-gray-500">{t('row_ai_estimation_singleops')}</td>
                <td className="p-4 text-gray-500">{t('row_ai_estimation_arborgold')}</td>
              </tr>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">{t('row_powerline_audit_feature')}</td>
                <td className="p-4 text-emerald-400 font-bold">{t('row_powerline_audit_arborai')}</td>
                <td className="p-4 text-gray-500">{t('row_powerline_audit_singleops')}</td>
                <td className="p-4 text-gray-500">{t('row_powerline_audit_arborgold')}</td>
              </tr>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">{t('row_transparent_pricing_feature')}</td>
                <td className="p-4 text-emerald-400 font-bold">{t('row_transparent_pricing_arborai')}</td>
                <td className="p-4 text-gray-500">{t('row_transparent_pricing_singleops')}</td>
                <td className="p-4 text-gray-500">{t('row_transparent_pricing_arborgold')}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="mt-16 text-center">
          <Link href="/dashboard" className="px-8 py-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold transition-all">
            {t('cta_get_started')}
          </Link>
        </div>
      </main>
    </div>
  );
}
