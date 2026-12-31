"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DEVICE_STATUSES } from "@/lib/constants";
import type { Device, Factory, Line } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function DevicesPage() {
  const { isAdmin, settings } = useAuth();
  const [devices, setDevices] = useState<Device[]>([]);
  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);

  const [search, setSearch] = useState("");
  const [factoryId, setFactoryId] = useState("");
  const [lineId, setLineId] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const canRegister = isAdmin || (settings?.allow_technician_device_registration ?? true);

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

  const loadDevices = () => {
    setLoading(true);
    setError(null);
    api
      .listDevices({ search: search.trim() || undefined, factory_id: factoryId, line_id: lineId, status })
      .then(setDevices)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load devices."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDevices();
  }, [factoryId, lineId, status]);

  return (
    <AppShell
      title="Device Registry"
      subtitle="Unique IoT devices identified by MCID and MAC Address"
      actions={
        canRegister ? (
          <Link
            href="/devices/new"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            Register Device
          </Link>
        ) : undefined
      }
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="grid gap-3 md:grid-cols-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadDevices();
              }}
              className="relative md:col-span-1"
            >
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search MCID or MAC..."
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
              {DEVICE_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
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
                  <th className="px-5 py-3">MCID</th>
                  <th className="px-5 py-3">MAC Address</th>
                  <th className="px-5 py-3">Factory / Line</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Repairs</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                      Loading devices...
                    </td>
                  </tr>
                ) : devices.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                      No devices match your filters.
                    </td>
                  </tr>
                ) : (
                  devices.map((d) => (
                    <tr key={d.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs font-semibold text-slate-900">
                        {d.mcid || "—"}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs text-slate-700">
                        {d.mac_address || "—"}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600">
                        {d.factory_name} / {d.line_name}
                      </td>
                      <td className="px-5 py-3">
                        <StatusBadge status={d.status} kind="device" />
                      </td>
                      <td className="px-5 py-3 text-xs font-semibold text-slate-700">
                        {d.repair_count}
                      </td>
                      <td className="px-5 py-3 text-right text-xs space-x-2 whitespace-nowrap">
                        <Link
                          href={`/devices/${d.id}`}
                          className="font-medium text-blue-600 hover:underline"
                        >
                          Details
                        </Link>
                        <Link
                          href={`/devices/${d.id}/history`}
                          className="font-medium text-slate-600 hover:underline"
                        >
                          History
                        </Link>
                        <Link
                          href={`/repairs/new?deviceId=${d.id}`}
                          className="font-medium text-emerald-600 hover:underline"
                        >
                          Repair
                        </Link>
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
