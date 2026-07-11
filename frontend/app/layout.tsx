import type {Metadata} from "next";import "./globals.css";import {AppShell} from "@/components/app-shell";
export const metadata:Metadata={title:{default:"FixRecall AI",template:"%s · FixRecall AI"},description:"The persistent memory for everything you own."};
const themeScript=`(()=>{try{const saved=localStorage.getItem('fixrecall-theme');const system=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';document.documentElement.dataset.theme=saved||system}catch{document.documentElement.dataset.theme='light'}})()`;
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{__html:themeScript}}/></head><body><AppShell>{children}</AppShell></body></html>}
