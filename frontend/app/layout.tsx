import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = { title: "FixRecall AI", description: "Persistent memory for everything you own" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><header className="border-b border-ink/10 bg-paper/90"><nav className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5"><Link href="/" className="text-xl font-black">FixRecall<span className="text-sage"> AI</span></Link><div className="flex gap-5 text-sm font-semibold"><Link href="/dashboard">Dashboard</Link><Link href="/assets">Assets</Link><Link href="/assets/new" className="rounded-full bg-ink px-4 py-2 text-white">Add asset</Link></div></nav></header><main className="mx-auto min-h-[80vh] max-w-6xl px-6 py-10">{children}</main><footer className="mx-auto max-w-6xl border-t border-ink/10 px-6 py-8 text-sm text-ink/60">FixRecall AI · Your ownership history, remembered.</footer></body></html>;
}
