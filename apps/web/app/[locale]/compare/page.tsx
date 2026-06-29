import { Link } from '@/i18n/routing';

export const metadata = {
  title: "ArborAI vs Competitors - SingleOps and Arborgold Comparison",
  description: "See why tree care companies are switching from legacy software platforms like SingleOps and Arborgold to our AI-native alternative.",
};

export default function ComparePage() {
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
        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-center mb-4">
          ArborAI vs <span className="text-emerald-400">Legacy Competitors</span>
        </h1>
        <p className="text-gray-400 text-center mb-16">Why tech-forward tree services are making the switch.</p>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border bg-card/50">
                <th className="p-4 font-bold text-gray-300">Feature</th>
                <th className="p-4 font-bold text-emerald-400">ArborAI</th>
                <th className="p-4 font-bold text-gray-400">SingleOps</th>
                <th className="p-4 font-bold text-gray-400">Arborgold</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">AI Visual Species & Height Estimation</td>
                <td className="p-4 text-emerald-400 font-bold">✓ (Gemini Flash Native)</td>
                <td className="p-4 text-gray-500">✗ Manual walking only</td>
                <td className="p-4 text-gray-500">✗ Manual input only</td>
              </tr>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">Powerline Proximity Auditing</td>
                <td className="p-4 text-emerald-400 font-bold">✓ Automatic overlay warnings</td>
                <td className="p-4 text-gray-500">✗ Text notes only</td>
                <td className="p-4 text-gray-500">✗ Text notes only</td>
              </tr>
              <tr className="border-b border-border">
                <td className="p-4 font-semibold text-white">Transparent SaaS Pricing</td>
                <td className="p-4 text-emerald-400 font-bold">✓ Direct online signup</td>
                <td className="p-4 text-gray-500">✗ Demo sales wall</td>
                <td className="p-4 text-gray-500">✗ Demo sales wall</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="mt-16 text-center">
          <Link href="/dashboard" className="px-8 py-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold transition-all">
            Get Started Instantly
          </Link>
        </div>
      </main>
    </div>
  );
}
