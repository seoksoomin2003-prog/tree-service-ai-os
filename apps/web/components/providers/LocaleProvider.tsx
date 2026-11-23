"use client";

import React, { createContext, useContext, useEffect, useState } from 'react';
import { useLocale } from 'next-intl';
import { useAuth } from './Providers';

export interface LocaleSettings {
  locale: string;
  currency: string;
  dateFormat: string;
  timeFormat: string;
  numberFormat: string;
}

export const defaultLocaleSettings: Record<string, LocaleSettings> = {
  'en-US': { locale: 'en-US', currency: 'USD', dateFormat: 'MM/DD/YYYY', timeFormat: '12h', numberFormat: 'en-US' },
  'en-CA': { locale: 'en-CA', currency: 'CAD', dateFormat: 'YYYY-MM-DD', timeFormat: '12h', numberFormat: 'en-CA' },
  'es-ES': { locale: 'es-ES', currency: 'EUR', dateFormat: 'DD/MM/YYYY', timeFormat: '24h', numberFormat: 'es-ES' },
  'fr-FR': { locale: 'fr-FR', currency: 'EUR', dateFormat: 'DD/MM/YYYY', timeFormat: '24h', numberFormat: 'fr-FR' },
  'de-DE': { locale: 'de-DE', currency: 'EUR', dateFormat: 'DD.MM.YYYY', timeFormat: '24h', numberFormat: 'de-DE' },
  'it-IT': { locale: 'it-IT', currency: 'EUR', dateFormat: 'DD/MM/YYYY', timeFormat: '24h', numberFormat: 'it-IT' },
  'nl-NL': { locale: 'nl-NL', currency: 'EUR', dateFormat: 'DD-MM-YYYY', timeFormat: '24h', numberFormat: 'nl-NL' },
  'ja-JP': { locale: 'ja-JP', currency: 'JPY', dateFormat: 'YYYY/MM/DD', timeFormat: '24h', numberFormat: 'ja-JP' },
  'ko-KR': { locale: 'ko-KR', currency: 'KRW', dateFormat: 'YYYY/MM/DD', timeFormat: '24h', numberFormat: 'ko-KR' },
  'zh-CN': { locale: 'zh-CN', currency: 'CNY', dateFormat: 'YYYY/MM/DD', timeFormat: '24h', numberFormat: 'zh-CN' },
  'ar-SA': { locale: 'ar-SA', currency: 'SAR', dateFormat: 'DD/MM/YYYY', timeFormat: '24h', numberFormat: 'ar-SA' },
  'en-AU': { locale: 'en-AU', currency: 'AUD', dateFormat: 'DD/MM/YYYY', timeFormat: '12h', numberFormat: 'en-AU' },
  'en-NZ': { locale: 'en-NZ', currency: 'NZD', dateFormat: 'DD/MM/YYYY', timeFormat: '12h', numberFormat: 'en-NZ' },
  'en-GB': { locale: 'en-GB', currency: 'GBP', dateFormat: 'DD/MM/YYYY', timeFormat: '12h', numberFormat: 'en-GB' },
};

const LocaleContext = createContext<LocaleSettings>({} as LocaleSettings);

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const routeLocale = useLocale();
  const { user } = useAuth();
  const [settings, setSettings] = useState<LocaleSettings>(
    defaultLocaleSettings[routeLocale] || defaultLocaleSettings['en-US']
  );

  useEffect(() => {
    // If user is logged in, use their tenant's settings
    if (user?.tenant) {
      const tenant = user.tenant;
      const localeKey = tenant.locale || routeLocale;
      const resolvedDefaults = defaultLocaleSettings[localeKey] || defaultLocaleSettings['en-US'];
      setSettings({
        locale: tenant.locale || resolvedDefaults.locale,
        currency: tenant.default_currency || resolvedDefaults.currency,
        dateFormat: tenant.date_format || resolvedDefaults.dateFormat,
        timeFormat: tenant.time_format || resolvedDefaults.timeFormat,
        numberFormat: tenant.number_format || resolvedDefaults.numberFormat || tenant.locale || resolvedDefaults.locale,
      });
    } else {
      // Otherwise, fallback to route locale settings
      setSettings(defaultLocaleSettings[routeLocale] || defaultLocaleSettings['en-US']);
    }
  }, [user, routeLocale]);

  return (
    <LocaleContext.Provider value={settings}>
      {children}
    </LocaleContext.Provider>
  );
}

export const useLocaleSettings = () => useContext(LocaleContext);
