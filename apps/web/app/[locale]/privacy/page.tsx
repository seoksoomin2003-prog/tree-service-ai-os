export default function PrivacyPage() {
  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">Privacy Policy</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">Last updated: {new Date().toLocaleDateString()}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">1. Information We Collect</h2>
        <p className="mb-4">We collect information that you provide directly to us, including your name, email address, phone number, and billing information when you register for an account or subscribe to our services.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">2. How We Use Your Information</h2>
        <p className="mb-4">We use the information we collect to provide, maintain, and improve our services, process payments, and communicate with you.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">3. Data Sharing and Disclosure</h2>
        <p className="mb-4">We do not share your personal information with third parties except as necessary to provide our services (e.g., payment processing via Stripe) or to comply with the law.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">4. Data Security</h2>
        <p className="mb-4">We take reasonable measures to help protect your personal information from loss, theft, misuse, and unauthorized access.</p>
      </div>
    </div>
  );
}
