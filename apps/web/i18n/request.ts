import {getRequestConfig} from 'next-intl/server';
import {defaultLocale, locales} from './routing';

type Messages = {[key: string]: string | Messages};

// Fills in any message a locale file does not have yet with the default
// locale's text, so a partly translated language shows English for the gap
// instead of a raw message key.
function withFallback(base: Messages, override: Messages): Messages {
  const merged: Messages = {...base};
  for (const [key, value] of Object.entries(override)) {
    const baseValue = base[key];
    merged[key] =
      value && typeof value === 'object' && baseValue && typeof baseValue === 'object'
        ? withFallback(baseValue, value)
        : value;
  }
  return merged;
}

export default getRequestConfig(async ({requestLocale}) => {
  const requested = await requestLocale;
  const locale =
    requested && (locales as readonly string[]).includes(requested) ? requested : defaultLocale;

  const fallback: Messages = (await import(`../messages/${defaultLocale}.json`)).default;
  const messages: Messages =
    locale === defaultLocale
      ? fallback
      : withFallback(fallback, (await import(`../messages/${locale}.json`)).default);

  return {locale, messages};
});
