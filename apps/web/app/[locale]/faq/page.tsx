import { Link } from '@/i18n/routing';

export const metadata = {
  title: "Frequently Asked Questions - ArborAI Support",
  description: "Get answers to common questions about tree service estimations, VLM calculations accuracy, and Stripe billing integrations.",
};

export default function FAQPage() {
  const faqs = [
    { q: "How accurate is the AI tree height estimation?", a: "Under daylight shooting conditions, the VLM estimates heights within a 5-10% tolerance margin compared to standard lidar yard tools." },
    { q: "Can my field crew use the app without mobile data?", a: "Yes. Our React Native / Expo technician app supports offline task logging, queueing completed updates to sync once connection returns." },
    { q: "How does the Stripe billing usage cycle work?", a: "You pay a base license subscription fee each month. Metered VLM analysis runs are charged as a tiny usage surcharge on your monthly invoice cycle." }
  ];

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

      <main className="max-w-3xl mx-auto px-6 py-20">
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-16">
          Frequently Asked <span className="text-emerald-400">Questions</span>
        </h1>

        <div className="space-y-8">
          {faqs.map((faq, i) => (
            <div key={i} className="p-6 rounded-2xl bg-card border border-border">
              <h3 className="text-lg font-bold text-white mb-2">{faq.q}</h3>
              <p className="text-gray-400 text-sm leading-relaxed">{faq.a}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
