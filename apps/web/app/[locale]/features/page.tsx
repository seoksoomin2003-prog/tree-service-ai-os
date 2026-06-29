import { Link } from '@/i18n/routing';

export const metadata = {
  title: "ArborAI Features - AI-Native Estimation & Dynamic Dispatching",
  description: "Explore ArborAI features including instant AI tree height estimations, powerline proximity warnings, and multi-crew visual scheduling.",
};

export default function FeaturesPage() {
  const features = [
    { title: "VLM Visual Ingestion", desc: "Upload a single site snapshot. Our VLM (Gemini Flash) detects species, heights, canopy volume, and structural risks instantly." },
    { title: "Dynamic Crew Dispatcher", desc: "Drag-and-drop calendar scheduler that matches crew skills, distance, and equipment to incoming jobs automatically." },
    { title: "Stripe Billing & Invoicing", desc: "Seamless invoice creation upon job sign-off. Supports credit cards, Apple Pay, and automated late-payment collection." },
    { title: "Safety Hazard Overlay", desc: "Automatically documents roof line overlays, powerline clearance boundaries, and public roadway zones." }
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

      <main className="max-w-5xl mx-auto px-6 py-20">
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-12">
          Engineered for <span className="text-emerald-400">High-Performance</span> Field Operations
        </h1>

        <div className="grid md:grid-cols-2 gap-8">
          {features.map((f, i) => (
            <div key={i} className="p-8 rounded-2xl bg-card border border-border transition-all hover:border-emerald-500/40">
              <h3 className="text-xl font-bold mb-2 text-white">{f.title}</h3>
              <p className="text-gray-400 text-sm leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>

        <div className="mt-16 text-center">
          <Link href="/contact" className="px-8 py-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold transition-all">
            Book a Demo
          </Link>
        </div>
      </main>
    </div>
  );
}
