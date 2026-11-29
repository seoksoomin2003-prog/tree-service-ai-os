import { getLocale, getTranslations } from 'next-intl/server';

export default async function CookiesPage() {
  const t = await getTranslations('CookiesPage');
  const locale = await getLocale();

  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">{t('title')}</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">{t('last_updated', { date: new Date().toLocaleDateString(locale) })}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('what_are_cookies_heading')}</h2>
        <p className="mb-4">{t('what_are_cookies_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('how_we_use_heading')}</h2>
        <p className="mb-4">{t('how_we_use_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('managing_cookies_heading')}</h2>
        <p className="mb-4">{t('managing_cookies_body')}</p>
      </div>
    </div>
  );
}
