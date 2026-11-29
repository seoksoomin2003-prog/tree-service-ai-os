import {Link} from '@/i18n/routing';
import {getTranslations} from 'next-intl/server';
import {setRequestLocale} from 'next-intl/server';

const KEYWORDS = [
  'tree-service-software',
  'arborist-software',
  'tree-service-crm',
  'tree-service-scheduling-software',
  'tree-service-invoicing-software',
  'tree-service-software-toronto',
  'tree-service-software-los-angeles',
  'arborist-software-london',
  'tree-service-crm-sydney',
  'tree-care'
];

export default async function SolutionsPage({
  params
}: {
  params: Promise<{locale: string}>;
}) {
  const {locale} = await params;
  setRequestLocale(locale);
  const t = await getTranslations('SolutionsPage');
  const tKeyword = await getTranslations('SolutionDetailPage');

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border px-6 py-4 flex justify-between items-center bg-card/50 backdrop-blur-md sticky top-0 z-50">
        <Link href="/" className="text-2xl font-black bg-gradient-to-r from-emerald-400 to-emerald-600 bg-clip-text text-transparent">
          ArborAI
        </Link>
        <Link href="/dashboard" className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white font-semibold transition-all">
          {t('console')}
        </Link>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-20 space-y-10">
        <div className="max-w-3xl space-y-4">
          <span className="text-xs uppercase tracking-widest text-emerald-400 font-bold px-3 py-1 bg-emerald-500/10 rounded-full border border-emerald-500/20">
            {t('badge')}
          </span>
          <h1 className="text-4xl md:text-5xl font-black tracking-tight">
            {t('title')}
          </h1>
          <p className="text-lg text-gray-400">
            {t('description')}
          </p>
        </div>

        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
          {KEYWORDS.map((keyword) => (
            <Link
              key={keyword}
              href={`/solutions/${keyword}`}
              className="p-6 rounded-2xl bg-card border border-border hover:border-emerald-500/40 hover:bg-white/5 transition-all"
            >
              <p className="text-xs uppercase tracking-wider text-emerald-400 font-bold mb-3">
                {t('cardLabel')}
              </p>
              <h2 className="text-xl font-bold text-white capitalize">
                {tKeyword(`keyword_${keyword.replace(/-/g, '_')}`)}
              </h2>
              <p className="text-sm text-gray-400 mt-3">
                {t('cardDescription')}
              </p>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
