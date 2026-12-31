"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Camera, QrCode, Search } from "lucide-react";
import { api } from "@/lib/api";
import {
  PROBLEM_CATEGORIES,
  PROBLEM_CATEGORY_LABELS,
  REPAIR_STATUSES,
} from "@/lib/constants";
import type { Factory, Line, Repair } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function RepairsPage() {
  const [repairs, setRepairs] = useState<Repair[]>([]);
  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);

  const [search, setSearch] = useState("");
  const [factoryId, setFactoryId] = useState("");
  const [lineId, setLineId] = useState("");
  const [status, setStatus] = useState("");
  const [category, setCategory] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [includeCancelled, setIncludeCancelled] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listFactories().then(setFactories).catch(() => {});
  }, []);

  useEffect(() => {
    if (!factoryId) {
      setLines([]);
      setLineId("");
      return;
    }
    api.listLines(factoryId).then(setLines).catch(() => {});
  }, [factoryId]);

  const loadRepairs = () => {
    setLoading(true);
    setError(null);
    api
      .listRepairs({
        search: search.trim() || undefined,
        factory_id: factoryId || undefined,
        line_id: lineId || undefined,
        status: status || undefined,
        problem_category: category || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        include_cancelled: includeCancelled,
      })
      .then(setRepairs)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load repairs."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRepairs();
  }, [factoryId, lineId, status, category, startDate, endDate, includeCancelled]);

  return (
    <AppShell
      title="Repair Records"
      subtitle="Search and filter complete repair history across all devices"
      actions={
        <Link
          href="/repairs/new"
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-blue-700"
        >
          <QrCode className="h-4 w-4" />
          Scan &amp; New Repair
        </Link>
      }
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
          <div className="grid gap-3 md:grid-cols-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadRepairs();
              }}
              className="relative"
            >
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ID, MCID, MAC, problem..."
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </form>

            <select
              value={factoryId}
              onChange={(e) => setFactoryId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Factories</option>
              {factories.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name}
                </option>
              ))}
            </select>

            <select
              value={lineId}
              onChange={(e) => setLineId(e.target.value)}
              disabled={!factoryId}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100"
            >
              <option value="">All Lines</option>
              {lines.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>

            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Statuses</option>
              {REPAIR_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid gap-3 md:grid-cols-4 items-center">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Categories</option>
              {PROBLEM_CATEGORIES.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>

            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              aria-label="Start date"
            />

            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              aria-label="End date"
            />

            <label className="inline-flex items-center gap-2 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={includeCancelled}
                onChange={(e) => setIncludeCancelled(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-blue-600"
              />
              Include cancelled
            </label>
          </div>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50 text-xs font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Repair ID</th>
                  <th className="px-5 py-3">MCID / MAC</th>
                  <th className="px-5 py-3">Location</th>
                  <th className="px-5 py-3">Category &amp; Problem</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3">Technician</th>
                  <th className="px-5 py-3">Photos</th>
                  <th className="px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={8} className="px-5 py-8 text-center text-xs text-slate-500">
                      Loading repair records...
                    </td>
                  </tr>
                ) : repairs.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-5 py-8 text-center text-xs text-slate-500">
                      No repair records match your filters.
                    </td>
                  </tr>
                ) : (
                  repairs.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs font-semibold">
                        <Link href={`/repairs/${r.id}`} className="text-blue-600 hover:underline">
                          {r.repair_code}
                        </Link>
                      </td>
                      <td className="px-5 py-3 text-xs">
                        <Link
                          href={`/devices/${r.device_id}/history`}
                          className="font-mono font-medium text-slate-900 hover:underline"
                        >
                          {r.mcid || "—"}
                        </Link>
                        {r.mac_address && (
                          <div className="font-mono text-[11px] text-slate-500">{r.mac_address}</div>
                        )}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600 whitespace-nowrap">
                        {r.factory_name} / {r.line_name}
                      </td>
                      <td className="px-5 py-3 text-xs">
                        <p className="font-medium text-slate-800">
                          {PROBLEM_CATEGORY_LABELS[r.problem_category] ?? r.problem_category}
                        </p>
                        <p className="line-clamp-1 max-w-xs text-slate-500">{r.problem}</p>
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600 whitespace-nowrap">
                        {r.repair_date}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600">
                        {r.technician_name || r.technician_username}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600">
                        <span className="inline-flex items-center gap-1">
                          <Camera className="h-3.5 w-3.5 text-slate-400" />
                          {r.photos.length}
                        </span>
                      </td>
                      <td className="px-5 py-3">
                        <StatusBadge status={r.status} />
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
