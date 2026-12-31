"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, Filter } from "lucide-react";
import { api } from "@/lib/api";
import {
  PROBLEM_CATEGORIES,
  PROBLEM_CATEGORY_LABELS,
  REPAIR_STATUSES,
} from "@/lib/constants";
import type { Factory, Line, Repair } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function ReportsPage() {
  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);
  const [rows, setRows] = useState<Repair[]>([]);

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [factoryId, setFactoryId] = useState("");
  const [lineId, setLineId] = useState("");
  const [status, setStatus] = useState("");
  const [problemCategory, setProblemCategory] = useState("");
  const [mcid, setMcid] = useState("");
  const [macAddress, setMacAddress] = useState("");

  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState<"xlsx" | "csv" | null>(null);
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

  const currentFilters = () => ({
    start_date: startDate || undefined,
    end_date: endDate || undefined,
    factory_id: factoryId || undefined,
    line_id: lineId || undefined,
    status: status || undefined,
    problem_category: problemCategory || undefined,
    mcid: mcid.trim() || undefined,
    mac_address: macAddress.trim() || undefined,
  });

  const loadReport = () => {
    setLoading(true);
    setError(null);
    api
      .getReportRepairs(currentFilters())
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load report."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadReport();
  }, []);

  const handleExport = async (format: "xlsx" | "csv") => {
    setExporting(format);
    setError(null);
    try {
      await api.downloadExport(format, currentFilters());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setExporting(null);
    }
  };

  return (
    <AppShell
      title="Reports & Export"
      subtitle="Filter repair data and export spreadsheet (.xlsx) or CSV (.csv) reports"
      actions={
        <>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("csv")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5" />
            {exporting === "csv" ? "Exporting..." : "Export CSV"}
          </button>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("xlsx")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            {exporting === "xlsx" ? "Exporting..." : "Export Excel (.xlsx)"}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadReport();
          }}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
        >
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Start Date</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">End Date</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Factory</label>
              <select
                value={factoryId}
                onChange={(e) => setFactoryId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">All Factories</option>
                {factories.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Line</label>
              <select
                value={lineId}
                onChange={(e) => setLineId(e.target.value)}
                disabled={!factoryId}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100"
              >
                <option value="">All Lines</option>
                {lines.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">All Statuses</option>
                {REPAIR_STATUSES.filter((s) => s.value !== "cancelled").map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">
                Problem Category
              </label>
              <select
                value={problemCategory}
                onChange={(e) => setProblemCategory(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">All Categories</option>
                {PROBLEM_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">MCID</label>
              <input
                type="text"
                value={mcid}
                onChange={(e) => setMcid(e.target.value)}
                placeholder="e.g. MCID001"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">MAC Address</label>
              <input
                type="text"
                value={macAddress}
                onChange={(e) => setMacAddress(e.target.value)}
                placeholder="e.g. AA:BB:CC"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="flex items-center justify-between border-t border-slate-100 pt-3">
            <p className="text-xs text-slate-500">
              {rows.length} record{rows.length === 1 ? "" : "s"} match the active filters
            </p>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Filter className="h-3.5 w-3.5" />
              {loading ? "Applying..." : "Apply Filters"}
            </button>
          </div>
        </form>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-100 bg-slate-50 font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Repair ID</th>
                  <th className="px-4 py-3">MCID</th>
                  <th className="px-4 py-3">MAC Address</th>
                  <th className="px-4 py-3">Factory</th>
                  <th className="px-4 py-3">Line</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Component</th>
                  <th className="px-4 py-3">Technician</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={10} className="px-4 py-8 text-center text-slate-500">
                      Loading report data...
                    </td>
                  </tr>
                ) : rows.length === 0 ? (
                  <tr>
                    <td colSpan={10} className="px-4 py-8 text-center text-slate-500">
                      No matching records found.
                    </td>
                  </tr>
                ) : (
                  rows.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono font-semibold">
                        <Link href={`/repairs/${r.id}`} className="text-blue-600 hover:underline">
                          {r.repair_code}
                        </Link>
                      </td>
                      <td className="px-4 py-3 font-mono">{r.mcid || "—"}</td>
                      <td className="px-4 py-3 font-mono">{r.mac_address || "—"}</td>
                      <td className="px-4 py-3">{r.factory_name}</td>
                      <td className="px-4 py-3">{r.line_name}</td>
                      <td className="px-4 py-3 whitespace-nowrap">{r.repair_date}</td>
                      <td className="px-4 py-3">
                        {PROBLEM_CATEGORY_LABELS[r.problem_category] ?? r.problem_category}
                      </td>
                      <td className="px-4 py-3">{r.component_replaced || "—"}</td>
                      <td className="px-4 py-3">{r.technician_name || r.technician_username}</td>
                      <td className="px-4 py-3">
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
