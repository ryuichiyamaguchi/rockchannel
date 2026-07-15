import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";

export const metadata: Metadata = {
  title: {
    default: "RockChannel | 全国クライミングジム検索",
    template: "%s | RockChannel",
  },
  description:
    "全国のクライミングジムを地図から検索。ボルダリング・リードのジムを都道府県や種目で絞り込めます。はじめてのジム探しに。",
  openGraph: {
    title: "RockChannel | 全国クライミングジム検索",
    description: "全国のクライミングジムを地図から検索できるポータルサイト。",
    type: "website",
    locale: "ja_JP",
    siteName: "RockChannel",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ja" className="h-full">
      <body className="flex min-h-full flex-col bg-background text-foreground">
        <Header />
        <main className="flex-1">{children}</main>
        <footer className="border-t border-black/5 bg-white py-6 text-center text-xs text-gray-400">
          © RockChannel — 全国クライミングジム検索
        </footer>
      </body>
    </html>
  );
}
