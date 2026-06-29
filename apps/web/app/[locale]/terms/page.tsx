export default function TermsPage() {
  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">Terms of Service</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">Last updated: {new Date().toLocaleDateString()}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">1. Acceptance of Terms</h2>
        <p className="mb-4">By accessing and using ArborAI, you accept and agree to be bound by the terms and provision of this agreement.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">2. Description of Service</h2>
        <p className="mb-4">ArborAI provides tree service management software, including quoting, scheduling, and AI-driven risk assessments.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">3. User Obligations</h2>
        <p className="mb-4">You agree to use the service only for lawful purposes and in accordance with these Terms. You are responsible for maintaining the confidentiality of your account.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">4. Payment and Billing</h2>
        <p className="mb-4">Subscription fees are billed in advance. There will be no refunds or credits for partial months of service, upgrade/downgrade refunds, or refunds for months unused.</p>
      </div>
    </div>
  );
}
