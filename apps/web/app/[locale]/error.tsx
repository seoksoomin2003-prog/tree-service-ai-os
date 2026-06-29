"use client";

import { AlertTriangle, Home } from 'lucide-react';
import Link from 'next/link';
import { useEffect } from 'react';

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string }
  reset: () => void
}) {
  useEffect(() => {
    console.error("Global Error Captured:", error);
  }, [error]);

  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center p-8 text-center animate-in fade-in duration-500">
      <div className="w-24 h-24 bg-red-500/10 border border-red-500/20 rounded-full flex items-center justify-center mb-8 shadow-[0_0_30px_rgba(239,68,68,0.1)]">
        <AlertTriangle className="w-12 h-12 text-red-500" />
      </div>
      <h1 className="text-4xl font-black text-white tracking-tight mb-4">Runtime Error</h1>
      <p className="text-gray-400 mb-8 max-w-md">
        We encountered an unexpected issue while rendering this page. Our technical team has been notified.
      </p>
      <div className="flex gap-4">
        <button 
          onClick={() => reset()}
          className="px-6 py-3 bg-red-500 hover:bg-red-600 text-white font-bold rounded-xl transition-all shadow-lg"
        >
          Try Again
        </button>
        <Link 
          href="/dashboard"
          className="px-6 py-3 bg-background border border-border hover:bg-white/5 text-white font-bold rounded-xl transition-all flex items-center gap-2"
        >
          <Home className="w-4 h-4" /> Go to Dashboard
        </Link>
      </div>
      {process.env.NODE_ENV === 'development' && (
        <div className="mt-12 p-6 bg-black/50 border border-red-500/30 rounded-xl text-left max-w-3xl w-full overflow-x-auto">
          <p className="text-red-400 font-mono text-sm">{error.message}</p>
          <pre className="text-gray-500 font-mono text-xs mt-4 whitespace-pre-wrap">{error.stack}</pre>
        </div>
      )}
    </div>
  );
}
