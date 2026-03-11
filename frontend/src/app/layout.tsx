import type { Metadata } from "next";
import { IBM_Plex_Serif, IBM_Plex_Sans, IBM_Plex_Mono } from "next/font/google";
import { TopNav } from "@/components/layout/top-nav";
import { Providers } from "@/components/layout/providers";
import "./globals.css";

const plexSerif = IBM_Plex_Serif({
  variable: "--font-serif",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});
const plexSans = IBM_Plex_Sans({
  variable: "--font-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});
const plexMono = IBM_Plex_Mono({
  variable: "--font-mono",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

export const metadata: Metadata = {
  title: "Financ.ia — Mexican Fintech AI Platform",
  description: "Market & Regulatory Intelligence for the Mexican Financial Ecosystem",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${plexSerif.variable} ${plexSans.variable} ${plexMono.variable} font-sans antialiased`}
      >
        <Providers>
          <div className="flex min-h-screen flex-col">
            <TopNav />
            <main className="flex-1">
              <div className="mx-auto max-w-[1440px] px-4 py-4">{children}</div>
            </main>
          </div>
        </Providers>
      </body>
    </html>
  );
}
