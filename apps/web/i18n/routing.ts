import {defineRouting} from 'next-intl/routing';
import {createNavigation} from 'next-intl/navigation';

export const locales = [
  'en-US', 'en-CA', 'fr-FR', 'de-DE', 'es-ES', 'it-IT', 'nl-NL',
  'ja-JP', 'ko-KR', 'zh-CN', 'ar-SA', 'en-AU', 'en-NZ', 'en-GB'
] as const;
export const defaultLocale = 'en-US';

export const routing = defineRouting({
  locales,
  defaultLocale,
  localePrefix: 'always'
});

// Lightweight wrappers around Next.js' navigation APIs
// that will consider the routing configuration
export const {Link, redirect, usePathname, useRouter} =
  createNavigation(routing);
