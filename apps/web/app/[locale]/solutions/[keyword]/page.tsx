import { notFound } from 'next/navigation';
import { Link } from '@/i18n/routing';

// Mock list of 100 keywords & locations to support dynamic SSG / SSR SEO landing pages
const KEYWORDS = [
  "tree-service-software",
  "arborist-software",
  "tree-service-crm",
  "tree-service-scheduling-software",
  "tree-service-invoicing-software",
  // Locations can be dynamically appended to form 100 combinations
  "tree-service-software-toronto",
  "tree-service-software-los-angeles",
  "arborist-software-london",
  "tree-service-crm-sydney",
  "tree-care"
];

interface Props {
  params: Promise<{
    locale: string;
    keyword: string;
  }>;
}

export async function generateStaticParams() {
  return KEYWORDS.map((keyword) => ({
    keyword,
  }));
}

import { setRequestLocale } from 'next-intl/server';

export default async function DynamicSEOPage({ params }: Props) {
  const { locale, keyword } = await params;
  setRequestLocale(locale);

  if (!KEYWORDS.includes(keyword)) {
    notFound();
  }

  const cleanKeyword = keyword.replace(/-/g, ' ');

  return (
    <div className="bg-background text-foreground min-h-screen">
      <header className="border-b border-border px-6 py-4 flex justify-between items-center bg-card/50 backdrop-blur-md sticky top-0 z-50">
        <Link href="/" className="text-2xl font-black bg-gradient-to-r from-emerald-400 to-emerald-600 bg-clip-text text-transparent">
          ArborAI
        </Link>
        <Link href="/dashboard" className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white font-semibold transition-all">
          Console
        </Link>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-20 space-y-12">
        <span className="text-xs uppercase tracking-widest text-emerald-400 font-bold px-3 py-1 bg-emerald-500/10 rounded-full border border-emerald-500/20">
          Industry Solutions Guide
        </span>
        <h1 className="text-4xl md:text-5xl font-black tracking-tight capitalize leading-tight">
          Next-Generation {cleanKeyword} for Tree Care Professionals
        </h1>

        <section className="text-gray-300 space-y-6 leading-relaxed text-base">
          <p className="text-lg text-emerald-300 font-semibold">
            In modern tree care operations, manual estimations and legacy paper logs are bottlenecks. ArborAI delivers the premier dynamic solution for your fleet.
          </p>
          <p>
            Whether you run a single-crew removal truck or coordinate hundreds of municipal dispatches, tracking height calculations, risk barriers, and customer balances requires precision software. Standard generic service tools lack arborist safety tags or height classification overlays. That is where ArborAI steps in.
          </p>
          <p>
            Our dynamic VLM (Vision Language Model) engine analyzes uploaded drone site surveys or ground photos. It automatically calculates building overlaps, estimates powerline distances, identifies tree species, and generates draft quotes instantly. This cuts response delays, enabling crews to win estimates before competitors can even visit the property.
          </p>
        </section>

        {/* Dynamic CTA */}
        <div className="p-8 rounded-2xl bg-gradient-to-br from-card to-emerald-950/20 border border-emerald-500/40 text-center">
          <h2 className="text-2xl font-extrabold mb-4 text-white">Optimize Your Tree Service Operations Today</h2>
          <p className="text-gray-400 mb-6 max-w-xl mx-auto">Get access to custom client management, dynamic routing maps, and instant Visual AI estimation runs.</p>
          <Link href="/dashboard" className="px-8 py-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold transition-all shadow-lg shadow-emerald-500/20">
            Start Free Trial
          </Link>
        </div>

        {/* Internal Links for SEO Spiders */}
        <section className="border-t border-border pt-12">
          <h3 className="font-bold text-gray-400 mb-4 uppercase tracking-wider text-xs">Explore More Locations</h3>
          <div className="flex flex-wrap gap-3">
            {KEYWORDS.map((k) => (
              <Link key={k} href={`/solutions/${k}`} className="text-sm text-emerald-400 hover:underline capitalize">
                {k.replace(/-/g, ' ')}
              </Link>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
