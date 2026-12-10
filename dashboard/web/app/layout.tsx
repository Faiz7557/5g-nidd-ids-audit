import type { Metadata } from "next";
import { Inter, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";
import { BRAND, TAGLINE } from "@/lib/brand";
import { getLang } from "@/lib/i18n-server";
import { LangProvider } from "@/lib/i18n";
import { Shell } from "@/components/shell";
import { Tour } from "@/components/tour";

const inter = Inter({ variable: "--font-inter", subsets: ["latin"] });
const plex = IBM_Plex_Mono({ variable: "--font-plex-mono", subsets: ["latin"], weight: ["400", "500", "600"] });

export const metadata: Metadata = {
  title: BRAND,
  description: TAGLINE.id,
};

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const lang = await getLang();
  return (
    <html lang={lang} className={`${inter.variable} ${plex.variable} antialiased`}>
      <body>
        <LangProvider initial={lang}>
          <Shell>{children}</Shell>
          <Tour />
          {process.env.NODE_ENV === "production" && (
            <script dangerouslySetInnerHTML={{ __html: "if('serviceWorker' in navigator)addEventListener('load',function(){navigator.serviceWorker.register('/sw.js')})" }} />
          )}
        </LangProvider>
      </body>
    </html>
  );
}
