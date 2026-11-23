"use client";

import { useLocale } from 'next-intl';
import { useRouter, usePathname } from '@/i18n/routing';
import { useRouter as useNextRouter } from 'next/navigation';
import { Globe } from 'lucide-react';
import React, { useState, useRef, useEffect } from 'react';

const locales = [
  { code: 'en-US', label: 'English (US)' },
  { code: 'en-CA', label: 'English (CA)' },
  { code: 'en-GB', label: 'English (UK)' },
  { code: 'en-AU', label: 'English (AU)' },
  { code: 'en-NZ', label: 'English (NZ)' },
  { code: 'es-ES', label: 'Español' },
  { code: 'fr-FR', label: 'Français' },
  { code: 'de-DE', label: 'Deutsch' },
  { code: 'it-IT', label: 'Italiano' },
  { code: 'nl-NL', label: 'Nederlands' },
  { code: 'ja-JP', label: '日本語' },
  { code: 'ko-KR', label: '한국어' },
  { code: 'zh-CN', label: '中文' },
  { code: 'ar-SA', label: 'العربية' },
];

export function LanguageSwitcher({ position = 'down' }: { position?: 'up' | 'down' }) {
  const locale = useLocale();
  const router = useRouter();
  const pathname = usePathname();
  const nextRouter = useNextRouter();
  const [isOpen, setIsOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const [isPending, startTransition] = React.useTransition();

  const handleLocaleChange = (newLocale: string) => {
    // Persist language preference via standard cookie
    document.cookie = `NEXT_LOCALE=${newLocale}; path=/; max-age=31536000; SameSite=Lax`;
    
    startTransition(() => {
      router.replace(pathname, { locale: newLocale });
      nextRouter.refresh();
    });
    
    setIsOpen(false);
  };

  const currentLabel = locales.find(l => l.code === locale)?.label || 'English';

  const positionClass = position === 'up' 
    ? 'bottom-full left-0 mb-2 origin-bottom-left' 
    : 'top-full right-0 mt-2 origin-top-right';

  return (
    <div className="relative" ref={ref}>
      <button 
        onClick={() => setIsOpen(!isOpen)}
        disabled={isPending}
        className="flex items-center gap-2 px-3 py-2 text-sm text-gray-300 hover:text-white bg-card/40 hover:bg-card/80 border border-border rounded-xl transition-all shadow-sm w-36 justify-between"
      >
        <div className="flex items-center gap-2 truncate">
          <Globe className="w-4 h-4 text-emerald-500" />
          <span className="truncate font-medium">{currentLabel}</span>
        </div>
        <svg className={`w-4 h-4 transition-transform ${isOpen ? (position === 'up' ? '-rotate-180' : 'rotate-180') : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      
      {isOpen && (
        <div className={`absolute ${positionClass} w-48 bg-card border border-border rounded-xl shadow-2xl z-50 transition-all duration-200 transform scale-100 opacity-100 max-h-72 overflow-y-auto`}>
          <div className="p-1">
            {locales.map((l) => (
              <button
                key={l.code}
                onClick={() => handleLocaleChange(l.code)}
                className={`w-full text-left px-3 py-2.5 text-sm rounded-lg transition-colors flex items-center justify-between ${
                  locale === l.code ? 'bg-emerald-500/10 text-emerald-400 font-bold' : 'text-gray-300 hover:bg-white/5 hover:text-white'
                }`}
              >
                {l.label}
                {locale === l.code && (
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.8)]" />
                )}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
