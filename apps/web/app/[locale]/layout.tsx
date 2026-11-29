export const dynamic = 'force-dynamic';

import type { Metadata } from "next";
import "../globals.css";

const OG_LOCALES: Record<string, string> = {
  'en-US': 'en_US', 'en-CA': 'en_CA', 'en-GB': 'en_GB', 'en-AU': 'en_AU', 'en-NZ': 'en_NZ',
  'fr-FR': 'fr_FR', 'de-DE': 'de_DE', 'es-ES': 'es_ES', 'it-IT': 'it_IT', 'nl-NL': 'nl_NL',
  'ja-JP': 'ja_JP', 'ko-KR': 'ko_KR', 'zh-CN': 'zh_CN', 'ar-SA': 'ar_SA',
};

export async function generateMetadata({
  params
}: {
  params: Promise<{locale: string}>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'Meta' });

  return {
    title: t('title'),
    description: t('description'),
    keywords: ["tree service software", "arborist app", "field service management", "arboriculture software", "ai tree estimator"],
    metadataBase: new URL('https://arborai.com'),
    alternates: {
      canonical: '/',
    },
    openGraph: {
      title: t('og_title'),
      description: t('og_description'),
      url: "https://arborai.com",
      siteName: "ArborAI",
      images: [
        {
          url: 'https://arborai.com/og-image.jpg',
          width: 1200,
          height: 630,
        },
      ],
      locale: OG_LOCALES[locale] || 'en_US',
      type: "website",
    },
    twitter: {
      card: 'summary_large_image',
      title: 'ArborAI',
      description: t('og_description'),
      creator: '@arborai',
      images: ['https://arborai.com/twitter-image.jpg'],
    },
  };
}

import { Providers } from "@/components/providers/Providers";
import { NextIntlClientProvider } from 'next-intl';
import { getMessages, getTranslations } from 'next-intl/server';
import { routing } from '@/i18n/routing';
import { setRequestLocale } from 'next-intl/server';

export function generateStaticParams() {
  return routing.locales.map((locale) => ({locale}));
}

export default async function RootLayout({
  children,
  params
}: {
  children: React.ReactNode;
  params: Promise<{locale: string}>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  // Providing all messages to the client
  // side is the easiest way to get started
  const messages = await getMessages();

  const dir = locale.startsWith('ar') ? 'rtl' : 'ltr';

  return (
    <html lang={locale} dir={dir} className="dark">
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              !function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.async=!0,p.src=s.api_host+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="capture identify alias people.set people.set_once set_config register register_once unregister opt_out_capturing has_opted_out_capturing opt_in_capturing reset isFeatureEnabled onFeatureFlags getFeatureFlag getFeatureFlagPayload reloadFeatureFlags group updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures getActiveMatchingSurveys getSurveys onSessionId".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
              posthog.init('phc_mock_key',{api_host:'https://app.posthog.com'})
            `,
          }}
        />
      </head>
      <body className="bg-background text-foreground min-h-screen antialiased">
        <NextIntlClientProvider key={locale} locale={locale} messages={messages}>
          <Providers>
            {children}
          </Providers>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
