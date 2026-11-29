import { Link } from '@/i18n/routing';
import { getTranslations } from 'next-intl/server';

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'ContactPage' });
  return {
    title: t('meta_title'),
    description: t('meta_description'),
  };
}

export default async function ContactPage() {
  const t = await getTranslations('ContactPage');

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

      <main className="max-w-md mx-auto px-6 py-20">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-black tracking-tight">{t('hero_title')}</h1>
          <p className="text-gray-400 mt-2">{t('hero_subtitle')}</p>
        </div>

        <div className="p-8 rounded-2xl bg-card border border-border">
          <form className="space-y-4" action="#" method="POST">
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('company_name_label')}</label>
              <input 
                type="text" 
                placeholder={t('company_name_placeholder')} 
                className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('work_email_label')}</label>
              <input 
                type="email" 
                placeholder="owner@company.com" 
                className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">{t('crew_count_label')}</label>
              <select className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm">
                <option>{t('crew_count_option_small')}</option>
                <option>{t('crew_count_option_medium')}</option>
                <option>{t('crew_count_option_large')}</option>
              </select>
            </div>
            <button 
              type="submit" 
              className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all text-sm"
            >
              {t('submit_button')}
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
