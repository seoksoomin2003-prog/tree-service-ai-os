import { getLocale, getTranslations } from 'next-intl/server';

export default async function PrivacyPage() {
  const t = await getTranslations('PrivacyPage');
  const locale = await getLocale();

  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">{t('title')}</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">{t('last_updated', { date: new Date().toLocaleDateString(locale) })}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('information_collected_heading')}</h2>
        <p className="mb-4">{t('information_collected_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('information_use_heading')}</h2>
        <p className="mb-4">{t('information_use_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('data_sharing_heading')}</h2>
        <p className="mb-4">{t('data_sharing_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('data_security_heading')}</h2>
        <p className="mb-4">{t('data_security_body')}</p>
      </div>
    </div>
  );
}
