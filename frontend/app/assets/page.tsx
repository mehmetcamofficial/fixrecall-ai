import Link from "next/link";
import { AssetCard } from "@/components/asset-card";
import { assetsWithFallback } from "@/lib/api";
export default async function Assets() { const assets = await assetsWithFallback(); return <div><div className="flex items-center justify-between"><div><p className="font-bold text-sage">INVENTORY</p><h1 className="text-4xl font-black">Your assets</h1></div><Link href="/assets/new" className="rounded-full bg-ink px-5 py-3 font-bold text-white">Add asset</Link></div><div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">{assets.map(asset => <AssetCard asset={asset} key={asset.id}/>)}</div></div>; }
