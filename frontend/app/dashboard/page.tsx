"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, loadAssets, type Asset, type Memory } from "@/lib/api";
import { DemoNotice, EmptyState, ErrorState, LoadingSkeleton, PageHeader, StatusBadge } from "@/components/ui";

export default function Dashboard() {
  const [assets, setAssets] = useState<Asset[] | null>(null);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [error, setError] = useState("");
  const [dataWarning, setDataWarning] = useState("");
  const [fallback, setFallback] = useState(false);

  const load = useCallback(async () => {
    setError(""); setDataWarning(""); setAssets(null); setMemories([]); setFallback(false);
    try {
      const assetResult = await loadAssets();
      setAssets(assetResult.assets); setFallback(assetResult.fallback);
      if (!assetResult.fallback && assetResult.assets.length) {
        const results = await Promise.allSettled(assetResult.assets.map((asset) => api.getMemories(asset.id)));
        setMemories(results.flatMap((result) => result.status === "fulfilled" ? result.value : []));
        const failures = results.filter((result) => result.status === "rejected").length;
        if (failures) setDataWarning(`Assets loaded, but memory data failed for ${failures} asset${failures === 1 ? "" : "s"}.`);
      }
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Unable to load dashboard data."); }
  }, []);

  useEffect(() => { void load(); }, [load]);
  const expiring = assets?.filter((asset) => asset.warranty_end_date && new Date(asset.warranty_end_date) > new Date() && +new Date(asset.warranty_end_date) - Date.now() < 90 * 864e5).length ?? 0;
  const observations = memories.filter((memory) => memory.memory_type === "ai_observation").length;

  return <div><PageHeader eyebrow="Overview" title="Your ownership memory, at a glance." description="Live signals derived from assets and their persistent memory timelines." action={<Link href="/assets/new" className="button">＋ New asset</Link>} />
    <div className="mt-8">{fallback && <DemoNotice />}{dataWarning && <div className="mb-5 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"><b>Partial data:</b> {dataWarning}</div>}
      {error ? <ErrorState message={error} onRetry={load} /> : !assets ? <LoadingSkeleton rows={4} /> : assets.length === 0 ? <EmptyState title="No live assets yet" description="The FixRecall API returned an empty asset list. Add an asset to begin building persistent memory." action={<Link className="button" href="/assets/new">Add your first asset</Link>} /> : <>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">{[["Total assets", assets.length], ["Memory events", memories.length], ["Guardian observations", observations], ["Warranties expiring", expiring], ["Needs attention", expiring]].map(([label, value]) => <div className="card" key={label}><p className="text-xs text-slate-500">{label}</p><p className="mt-4 text-3xl font-semibold">{value}</p></div>)}</div>
        <div className="mt-6 grid gap-6 lg:grid-cols-[1.3fr_.7fr]"><section className="card"><div className="flex items-center justify-between"><h2 className="font-medium">Recent activity</h2><Link href="/memory" className="text-xs text-cyan-300">Explore memory →</Link></div>{memories.length ? <div className="mt-4 space-y-4">{[...memories].sort((a, b) => +new Date(b.occurred_at) - +new Date(a.occurred_at)).slice(0, 5).map((memory) => <div key={memory.id} className="flex gap-3 border-t border-white/10 pt-4"><i className="mt-1 h-2 w-2 rounded-full bg-cyan-500" /><div><p className="text-sm">{memory.title}</p><p className="mt-1 text-xs text-slate-500">{memory.memory_type} · {new Date(memory.occurred_at).toLocaleDateString()}</p></div></div>)}</div> : <EmptyState title="No memory activity yet" description="The assets request succeeded. Memory events will appear here as ownership history accumulates." />}</section>
          <section className="card"><h2 className="font-medium">Guardian alerts</h2><div className="mt-4 space-y-3">{expiring ? <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950"><StatusBadge tone="warn">Warranty</StatusBadge><p className="mt-3 text-sm">{expiring} warranty expires within 90 days.</p></div> : <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-950"><StatusBadge tone="good">Clear</StatusBadge><p className="mt-3 text-sm">No immediate warranty alerts.</p></div>}<p className="text-xs leading-5 text-slate-500">Recurring and safety alerts appear after Guardian analyzes stored evidence.</p></div></section></div></>}
    </div></div>;
}
