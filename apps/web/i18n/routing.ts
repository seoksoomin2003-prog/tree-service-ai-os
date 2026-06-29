import {defineRouting} from 'next-intl/routing';
import {createNavigation} from 'next-intl/navigation';

export const locales = ['en', 'es', 'fr', 'de', 'ja', 'zh', 'ar'] as const;
export const defaultLocale = 'en';

export const routing = defineRouting({
  locales,
  defaultLocale
});

// Lightweight wrappers around Next.js' navigation APIs
// that will consider the routing configuration
export const {Link, redirect, usePathname, useRouter} =
  createNavigation(routing);
