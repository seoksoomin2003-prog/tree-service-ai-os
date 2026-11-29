import { Ghost, ArrowLeft } from 'lucide-react';
import { getTranslations } from 'next-intl/server';
import { Link } from '@/i18n/routing';

export default async function NotFound() {
  const t = await getTranslations('SystemPages.not_found');

  return (
    <div className="min-h-[80vh] flex flex-col items-center justify-center p-8 text-center animate-in fade-in duration-500">
      <div className="relative mb-8">
         <div className="absolute inset-0 bg-emerald-500/20 blur-[50px] rounded-full"></div>
         <Ghost className="w-32 h-32 text-emerald-500/50 animate-bounce relative z-10" />
      </div>
      <h1 className="text-6xl font-black text-white tracking-tight mb-2">404</h1>
      <h2 className="text-2xl font-bold text-gray-300 mb-6">{t('title')}</h2>
      <p className="text-gray-400 mb-10 max-w-md">
        {t('description')}
      </p>
      <Link 
        href="/dashboard"
        className="px-8 py-4 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all flex items-center gap-3 shadow-[0_0_20px_rgba(16,185,129,0.3)] hover:shadow-[0_0_30px_rgba(16,185,129,0.5)]"
      >
        <ArrowLeft className="w-5 h-5" /> {t('return_to_dashboard')}
      </Link>
    </div>
  );
}
