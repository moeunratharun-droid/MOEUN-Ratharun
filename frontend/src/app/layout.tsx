import type { Metadata } from "next";
import { Kantumruy_Pro } from "next/font/google";
import "katex/dist/katex.min.css";
import "./globals.css";

const kantumruy = Kantumruy_Pro({
  subsets: ["khmer", "latin"],
  weight: ["400", "600"],
  variable: "--font-kantumruy",
  display: "swap",
});

export const metadata: Metadata = {
  title: "ដោះស្រាយគណិតវិទ្យា | ទម្រង់សរសេរប្រឡង",
  description: "ម៉ាស៊ីនដោះស្រាយសមីការដឺក្រេទីពីរ តាមទម្រង់សរសេរប្រឡងផ្លូវការជាភាសាខ្មែរ",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="km" className={kantumruy.variable}>
      <body className="min-h-screen bg-white text-ink font-khmer">{children}</body>
    </html>
  );
}