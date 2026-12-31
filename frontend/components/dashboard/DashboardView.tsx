"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Activity, CheckCircle2, Clock, Cpu, QrCode, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import { PROBLEM_CATEGORY_LABELS } from "@/lib/constants";
import type { AaronStatus, DashboardSummary } from "@/lib/types";
import { StatusBadge } from "@/components/common/StatusBadge";

export function DashboardView() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [aaron, setAaron] = useState<AaronStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboardSummary()
      .then(setSummary)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard."));
    api.getAaronStatus().then(setAaron).catch(() => {});
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  if (!summary) {
    return <div className="py-12 text-center text-sm text-slate-500">Loading dashboard metrics...</div>;
  }

  const maxFactory = Math.max(1, ...summary.repairs_by_factory.map((f) => f.repair_count));
  const maxLine = Math.max(1, ...summary.repairs_by_line.map((l) => l.repair_count));

  const kpis = [
    {
      label: "Registered Devices",
      value: summary.total_devices,
      icon: Cpu,
      tone: "text-blue-600 bg-blue-50",
    },
    {
      label: "Total Repair Records",
      value: summary.total_repairs,
      icon: Wrench,
      tone: "text-slate-700 bg-slate-100",
    },
    {
      label: "Completed Repairs",
      value: summary.completed_repairs,
      icon: CheckCircle2,
      tone: "text-emerald-600 bg-emerald-50",
    },
    {
      label: "Pending & In Progress",
      value: summary.pending_repairs + summary.in_progress_repairs,
      icon: Clock,
      tone: "text-amber-600 bg-amber-50",
    },
  ];

  return (
    <div className="space-y-6">
      {aaron && (
        <div
          className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3 text-xs ${
            aaron.reachable
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-slate-200 bg-white text-slate-600"
          }`}
        >
          <div className="flex items-center gap-2">
            <Activity
              className={`h-4 w-4 ${aaron.reachable ? "text-emerald-600" : "text-slate-400"}`}
            />
            <span>
              <strong>Aaron Core v3.5:</strong>{" "}
              {aaron.reachable
                ? `Connected (${aaron.base_url}) · MQTT ${aaron.mqtt_prefix}/# · MinIO bucket "${aaron.minio_bucket}"`
                : aaron.configured
                  ? `Offline / unreachable (${aaron.base_url})`
                  : "Standalone mode (AARON_API_KEY not configured)"}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/tickets" className="font-medium text-blue-600 hover:underline">
              Auto-Tickets
            </Link>
            <Link href="/homelab" className="font-medium text-blue-600 hover:underline">
              Homelab Hub →
            </Link>
          </div>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div
              key={kpi.label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <p className="text-xs font-medium text-slate-500">{kpi.label}</p>
                <span className={`rounded-lg p-2 ${kpi.tone}`}>
                  <Icon className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">{kpi.value}</p>
            </div>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Repairs by Factory</h2>
          {summary.repairs_by_factory.length === 0 ? (
            <p className="text-xs text-slate-500">No factories registered yet.</p>
          ) : (
            <div className="space-y-3">
              {summary.repairs_by_factory.map((item) => (
                <div key={item.factory_id}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {item.factory_name}{" "}
                      <span className="text-slate-400">({item.factory_code})</span>
                    </span>
                    <span className="font-semibold text-slate-900">{item.repair_count}</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-blue-600 transition-all"
                      style={{ width: `${(item.repair_count / maxFactory) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Repairs by Line</h2>
          {summary.repairs_by_line.length === 0 ? (
            <p className="text-xs text-slate-500">No production lines registered yet.</p>
          ) : (
            <div className="space-y-3">
              {summary.repairs_by_line.slice(0, 8).map((item) => (
                <div key={item.line_id}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {item.factory_name} / {item.line_name}
                    </span>
                    <span className="font-semibold text-slate-900">{item.repair_count}</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-emerald-600 transition-all"
                      style={{ width: `${(item.repair_count / maxLine) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <h2 className="text-sm font-semibold text-slate-900">Recent Repair Activity</h2>
          <Link
            href="/repairs/new"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-700"
          >
            <QrCode className="h-3.5 w-3.5" />
            New Repair
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50 text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-6 py-3">Repair ID</th>
                <th className="px-6 py-3">Device</th>
                <th className="px-6 py-3">Location</th>
                <th className="px-6 py-3">Category</th>
                <th className="px-6 py-3">Date</th>
                <th className="px-6 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.recent_repairs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-xs text-slate-500">
                    No repair records yet. Scan a device to create your first repair.
                  </td>
                </tr>
              ) : (
                summary.recent_repairs.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-mono text-xs font-semibold">
                      <Link href={`/repairs/${r.id}`} className="text-blue-600 hover:underline">
                        {r.repair_code}
                      </Link>
                    </td>
                    <td className="px-6 py-3 text-xs">
                      <Link
                        href={`/devices/${r.device_id}`}
                        className="font-mono font-medium text-slate-900 hover:underline"
                      >
                        {r.mcid || r.mac_address}
                      </Link>
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">
                      {r.factory_name} / {r.line_name}
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">
                      {PROBLEM_CATEGORY_LABELS[r.problem_category] ?? r.problem_category}
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">{r.repair_date}</td>
                    <td className="px-6 py-3">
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
  );
}
