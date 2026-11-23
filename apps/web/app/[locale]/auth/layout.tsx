import React from 'react';
import { LanguageSwitcher } from "@/components/LanguageSwitcher";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="relative min-h-screen">
      <div className="absolute top-6 right-6 z-50 rtl:right-auto rtl:left-6">
        <LanguageSwitcher position="down" />
      </div>
      {children}
    </div>
  );
}
