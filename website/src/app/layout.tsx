import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "SPPU Placement Portal", template: "%s | SPPU Placement Portal" },
  description: "Jobs for graduates of Savitribai Phule Pune University.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>
        <header>
          <Link href="/">SPPU Placement Portal</Link>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
