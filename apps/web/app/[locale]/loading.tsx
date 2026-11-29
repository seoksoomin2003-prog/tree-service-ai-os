import { Loader2 } from 'lucide-react';
import { useTranslations } from 'next-intl';

export default function GlobalLoading() {
  const t = useTranslations('SystemPages.loading');

  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center p-8 text-center animate-in fade-in duration-500">
      <Loader2 className="w-12 h-12 text-emerald-500 animate-spin mb-4" />
      <h2 className="text-xl font-bold text-white tracking-tight">{t('title')}</h2>
      <p className="text-sm text-gray-400 mt-2">{t('description')}</p>
    </div>
  );
}
