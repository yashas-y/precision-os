import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PrecisionOS — AI operating system for personalized medicine",
  description:
    "A workspace where AI agents continuously analyze health data — transparent, evidence-based, and always citing sources.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>{children}</body>
    </html>
  );
}
