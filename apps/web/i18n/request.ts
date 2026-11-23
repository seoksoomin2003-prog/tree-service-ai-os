import {getRequestConfig} from 'next-intl/server';
import {locales} from './routing';

export default getRequestConfig(async ({locale}) => {
  let activeLocale = locale;
  if (!activeLocale || !locales.includes(activeLocale as any)) {
    activeLocale = 'en-US';
  }

  try {
    const messages = (await import(`../messages/${activeLocale}.json`)).default;
    return {
      locale: activeLocale,
      messages
    };
  } catch (err: any) {
    console.error(`FAILED TO IMPORT MESSAGES FOR ${activeLocale}:`, err.message);
    throw err;
  }
});
