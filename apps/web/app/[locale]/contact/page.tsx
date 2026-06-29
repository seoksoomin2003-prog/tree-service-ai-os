import { Link } from '@/i18n/routing';

export const metadata = {
  title: "Book a Demo - Contact ArborAI Enterprise Sales",
  description: "Schedule a personalized walkthrough of the ArborAI visual estimation console and crew dispatch workflow.",
};

export default function ContactPage() {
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

      <main className="max-w-md mx-auto px-6 py-20">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-black tracking-tight">Request a Demo</h1>
          <p className="text-gray-400 mt-2">See how ArborAI can streamline your fleet dispatches.</p>
        </div>

        <div className="p-8 rounded-2xl bg-card border border-border">
          <form className="space-y-4" action="#" method="POST">
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">Company Name</label>
              <input 
                type="text" 
                placeholder="Apex Tree Service..." 
                className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">Work Email</label>
              <input 
                type="email" 
                placeholder="owner@company.com" 
                className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wider text-gray-400 font-bold mb-2">Active Fleet Crews</label>
              <select className="w-full px-4 py-3 rounded-xl bg-background border border-border focus:border-emerald-500/50 focus:outline-none text-white text-sm">
                <option>1-3 Crews</option>
                <option>4-10 Crews</option>
                <option>10+ Crews</option>
              </select>
            </div>
            <button 
              type="submit" 
              className="w-full py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-extrabold rounded-xl transition-all text-sm"
            >
              Book Walkthrough
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
