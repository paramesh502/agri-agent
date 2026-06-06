import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgriAgent — AI Copilot for Farmers",
  description: "Agentic AI assistant for crop advice, disease detection, weather, and market prices",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
