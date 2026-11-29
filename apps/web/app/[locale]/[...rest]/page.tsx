import { notFound } from 'next/navigation';

// Any path under a locale that no page matches ends up here, so the visitor
// gets the translated not-found screen instead of Next.js' built-in English one.
export default function CatchAllPage() {
  notFound();
}
