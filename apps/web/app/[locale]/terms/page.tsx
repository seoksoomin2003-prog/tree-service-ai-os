import { getLocale, getTranslations } from 'next-intl/server';

export default async function TermsPage() {
  const t = await getTranslations('TermsPage');
  const locale = await getLocale();

  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">{t('title')}</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">{t('last_updated', { date: new Date().toLocaleDateString(locale) })}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('acceptance_heading')}</h2>
        <p className="mb-4">{t('acceptance_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('service_description_heading')}</h2>
        <p className="mb-4">{t('service_description_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('user_obligations_heading')}</h2>
        <p className="mb-4">{t('user_obligations_body')}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">{t('payment_billing_heading')}</h2>
        <p className="mb-4">{t('payment_billing_body')}</p>
      </div>
    </div>
  );
}
