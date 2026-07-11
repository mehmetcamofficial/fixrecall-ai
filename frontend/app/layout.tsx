import type {Metadata} from "next";import "./globals.css";import {AppShell} from "@/components/app-shell";
export const metadata:Metadata={title:{default:"FixRecall AI",template:"%s · FixRecall AI"},description:"The persistent memory for everything you own."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><AppShell>{children}</AppShell></body></html>}
