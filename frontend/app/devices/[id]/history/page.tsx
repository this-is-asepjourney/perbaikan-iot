"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, Camera, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import { PROBLEM_CATEGORY_LABELS } from "@/lib/constants";
import type { Device, Repair } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function DeviceHistoryPage() {
  const params = useParams<{ id: string }>();
  const [device, setDevice] = useState<Device | null>(null);
  const [repairs, setRepairs] = useState<Repair[]>([]);
  const [includeCancelled, setIncludeCancelled] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params.id) return;
    setLoading(true);
    Promise.all([
      api.getDevice(params.id),
      api.getDeviceRepairs(params.id, includeCancelled),
    ])
      .then(([dev, hist]) => {
        setDevice(dev);
        setRepairs(hist);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load history."))
      .finally(() => setLoading(false));
  }, [params.id, includeCancelled]);

  return (
    <AppShell
      title={device ? `Repair History — ${device.mcid || device.mac_address}` : "Repair History"}
      subtitle={
        device
          ? `MCID: ${device.mcid || "—"} · MAC: ${device.mac_address || "—"} · ${device.factory_name} / ${device.line_name}`
          : "Loading..."
      }
      actions={
        device ? (
          <>
            <Link
              href={`/devices/${device.id}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Device Info
            </Link>
            <Link
              href={`/repairs/new?deviceId=${device.id}`}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700"
            >
              <Wrench className="h-3.5 w-3.5" />
              New Repair
            </Link>
          </>
        ) : undefined
      }
    >
      <div className="mx-auto max-w-4xl space-y-4">
        <div className="flex items-center justify-between">
          <p className="text-xs text-slate-500">
            Showing {repairs.length} historical repair record{repairs.length === 1 ? "" : "s"}
          </p>
          <label className="inline-flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={includeCancelled}
              onChange={(e) => setIncludeCancelled(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-blue-600"
            />
            Include cancelled records
          </label>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <p className="py-12 text-center text-sm text-slate-500">Loading repair timeline...</p>
        ) : repairs.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
            No repair history recorded for this device yet.
          </div>
        ) : (
          <div className="relative space-y-4 border-l-2 border-slate-200 pl-6">
            {repairs.map((r) => (
              <div
                key={r.id}
                className="relative rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <span className="absolute -left-[31px] top-6 h-3.5 w-3.5 rounded-full border-2 border-white bg-blue-600 shadow" />
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/repairs/${r.id}`}
                        className="font-mono text-sm font-bold text-blue-600 hover:underline"
                      >
                        {r.repair_code}
                      </Link>
                      <StatusBadge status={r.status} />
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      {r.repair_date} &middot; {r.factory_name} / {r.line_name} &middot;{" "}
                      {PROBLEM_CATEGORY_LABELS[r.problem_category] ?? r.problem_category}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    <Camera className="h-3.5 w-3.5" />
                    <span>{r.photos.length} photo{r.photos.length === 1 ? "" : "s"}</span>
                  </div>
                </div>

                <div className="mt-3 grid gap-3 text-xs sm:grid-cols-2">
                  <div>
                    <p className="font-semibold text-slate-600">Problem</p>
                    <p className="mt-0.5 text-slate-800">{r.problem}</p>
                  </div>
                  <div>
                    <p className="font-semibold text-slate-600">Repair Action</p>
                    <p className="mt-0.5 text-slate-800">{r.repair_action || "—"}</p>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2 text-[11px] text-slate-500">
                  <span>
                    Technician: <strong>{r.technician_name || r.technician_username}</strong>
                    {r.component_replaced && ` · Component: ${r.component_replaced}`}
                  </span>
                  <Link href={`/repairs/${r.id}`} className="font-medium text-blue-600 hover:underline">
                    View Details &amp; Photos →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
