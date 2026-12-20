import type { Metadata, Viewport } from "next";
import "./globals.css";
import "./research.css";
import "./mobile.css";

export const metadata: Metadata = {
  title: "Buffett AI · 巴菲特投资研究院",
  description: "查阅一手资料、研究企业、估算内在价值，记录并复盘投资判断。",
  icons: { icon: "/mark.svg" }
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#fcfaf5" };
export default function RootLayout({children}: Readonly<{children: React.ReactNode}>) {
  return <html lang="zh-CN"><head><link rel="preload" href="/title-font.ttf" as="font" type="font/ttf" crossOrigin="anonymous" /></head><body>{children}</body></html>
}
