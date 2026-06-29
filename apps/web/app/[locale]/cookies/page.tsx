export default function CookiesPage() {
  return (
    <div className="container mx-auto py-12 px-4 md:px-6 max-w-4xl">
      <h1 className="text-4xl font-bold mb-8">Cookie Policy</h1>
      <div className="prose dark:prose-invert max-w-none">
        <p className="mb-4">Last updated: {new Date().toLocaleDateString()}</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">1. What Are Cookies</h2>
        <p className="mb-4">Cookies are small text files that are placed on your computer or mobile device when you visit a website. They are widely used in order to make websites work, or work more efficiently, as well as to provide information to the owners of the site.</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">2. How We Use Cookies</h2>
        <p className="mb-4">We use cookies for several reasons. Some cookies are required for technical reasons in order for our website to operate (Essential Cookies). Other cookies enable us to track and target the interests of our users to enhance the experience on our site (Analytics Cookies).</p>
        <h2 className="text-2xl font-semibold mt-8 mb-4">3. Managing Cookies</h2>
        <p className="mb-4">You have the right to decide whether to accept or reject cookies. You can set or amend your web browser controls to accept or refuse cookies.</p>
      </div>
    </div>
  );
}
