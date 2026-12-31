"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CalendarCheck,
  CheckCircle2,
  ClipboardList,
  Cpu,
  Play,
  Plus,
  RefreshCw,
  Search,
  SkipForward,
  Ticket,
  Trash2,
  Wrench,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  Device,
  PlanPriority,
  PlanStatus,
  RepairPlanItem,
  RepairTicket,
} from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";

function todayDateString(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

const PRIORITY_BADGE: Record<PlanPriority, string> = {
  high: "bg-red-50 text-red-700 border-red-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-slate-100 text-slate-700 border-slate-200",
};

const STATUS_BADGE: Record<PlanStatus, string> = {
  planned: "bg-blue-50 text-blue-700 border-blue-200",
  in_progress: "bg-amber-50 text-amber-700 border-amber-200",
  done: "bg-emerald-50 text-emerald-700 border-emerald-200",
  skipped: "bg-slate-100 text-slate-500 border-slate-200",
};

const STATUS_LABEL: Record<PlanStatus, string> = {
  planned: "Planned",
  in_progress: "In Progress",
  done: "Done",
  skipped: "Skipped",
};

export default function PlanPage() {
  const [planDate, setPlanDate] = useState<string>(todayDateString);
  const [plans, setPlans] = useState<RepairPlanItem[]>([]);
  const [devices, setDevices] = useState<Device[]>([]);
  const [tickets, setTickets] = useState<RepairTicket[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const [pickerTab, setPickerTab] = useState<"devices" | "tickets">("devices");
  const [searchQuery, setSearchQuery] = useState("");
  const [priority, setPriority] = useState<PlanPriority>("medium");
  const [assignedTo, setAssignedTo] = useState("");
  const [notes, setNotes] = useState("");
  const [manualSerial, setManualSerial] = useState("");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [planRows, deviceRows, ticketRows] = await Promise.all([
        api.listPlans({ plan_date: planDate }),
        api.listDevices({ limit: 200 }),
        api.listTickets({ status: "open", limit: 100 }),
      ]);
      setPlans(planRows);
      setDevices(deviceRows);
      setTickets(ticketRows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load repair plan.");
    } finally {
      setLoading(false);
    }
  }, [planDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const plannedSerials = useMemo(
    () => new Set(plans.map((p) => p.device_serial.toLowerCase())),
    [plans]
  );

  const filteredPlans = useMemo(() => {
    if (statusFilter === "all") return plans;
    return plans.filter((item) => item.status === statusFilter);
  }, [plans, statusFilter]);

  const stats = useMemo(() => {
    return {
      total: plans.length,
      inProgress: plans.filter((p) => p.status === "in_progress").length,
      done: plans.filter((p) => p.status === "done").length,
      high: plans.filter((p) => p.priority === "high" && p.status !== "done").length,
    };
  }, [plans]);

  const filteredDevices = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return devices;
    return devices.filter((d) => {
      const serial = (d.mcid || d.mac_address || "").toLowerCase();
      const factory = (d.factory_name || "").toLowerCase();
      const line = (d.line_name || "").toLowerCase();
      return serial.includes(q) || factory.includes(q) || line.includes(q);
    });
  }, [devices, searchQuery]);

  const filteredTickets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return tickets;
    return tickets.filter(
      (t) =>
        t.device_serial.toLowerCase().includes(q) ||
        t.title.toLowerCase().includes(q) ||
        t.ticket_code.toLowerCase().includes(q)
    );
  }, [tickets, searchQuery]);

  const handleAddToPlan = async (params: {
    device_serial: string;
    device_id?: string | null;
    ticket_id?: number | null;
    defaultNotes?: string;
    defaultPriority?: PlanPriority;
  }) => {
    const serial = params.device_serial.trim();
    if (!serial) return;
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      await api.createPlanItem({
        plan_date: planDate,
        device_serial: serial,
        device_id: params.device_id ?? null,
        ticket_id: params.ticket_id ?? null,
        priority: params.defaultPriority ?? priority,
        assigned_to: assignedTo.trim(),
        notes: (notes.trim() || params.defaultNotes || "").trim(),
      });
      setSuccess(`Device ${serial} ditambahkan ke plan ${planDate}.`);
      setNotes("");
      setManualSerial("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add device to plan.");
    } finally {
      setBusy(false);
    }
  };

  const handleStatusChange = async (item: RepairPlanItem, nextStatus: PlanStatus) => {
    setBusy(true);
    setError(null);
    try {
      await api.updatePlanItem(item.id, { status: nextStatus });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update plan status.");
    } finally {
      setBusy(false);
    }
  };

  const handlePriorityChange = async (item: RepairPlanItem, nextPriority: PlanPriority) => {
    setBusy(true);
    setError(null);
    try {
      await api.updatePlanItem(item.id, { priority: nextPriority });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update priority.");
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (item: RepairPlanItem) => {
    setBusy(true);
    setError(null);
    try {
      await api.deletePlanItem(item.id);
      setSuccess(`Device ${item.device_serial} dihapus dari plan.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove plan item.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell
      title="Daily Repair Plan"
      subtitle="Tentukan daftar device yang akan diperbaiki hari ini"
      actions={
        <div className="flex items-center gap-2">
          <input
            type="date"
            value={planDate}
            onChange={(e) => setPlanDate(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
          />
          <button
            type="button"
            onClick={() => setPlanDate(todayDateString())}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Hari Ini
          </button>
          <button
            type="button"
            onClick={loadData}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {success && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
            {success}
          </div>
        )}

        {/* KPI Summary */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Total Direncanakan</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">{stats.total}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Sedang Dikerjakan</p>
            <p className="mt-1 text-2xl font-bold text-amber-600">{stats.inProgress}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Selesai</p>
            <p className="mt-1 text-2xl font-bold text-emerald-600">{stats.done}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Prioritas Tinggi (Sisa)</p>
            <p className="mt-1 text-2xl font-bold text-red-600">{stats.high}</p>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left: Planned Devices Queue */}
          <div className="lg:col-span-7 space-y-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CalendarCheck className="h-4 w-4 text-blue-600" />
                  <h2 className="text-sm font-semibold text-slate-900">
                    Antrian Perbaikan ({planDate})
                  </h2>
                </div>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-700"
                >
                  <option value="all">Semua Status</option>
                  <option value="planned">Planned</option>
                  <option value="in_progress">In Progress</option>
                  <option value="done">Done</option>
                  <option value="skipped">Skipped</option>
                </select>
              </div>

              {loading ? (
                <p className="py-8 text-center text-sm text-slate-500">Memuat rencana perbaikan...</p>
              ) : filteredPlans.length === 0 ? (
                <div className="rounded-lg border border-dashed border-slate-300 p-8 text-center">
                  <ClipboardList className="mx-auto h-8 w-8 text-slate-300" />
                  <p className="mt-2 text-sm font-medium text-slate-700">
                    Belum ada device dipilih untuk tanggal {planDate}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Pilih device dari daftar di sebelah kanan untuk menentukan target perbaikan hari ini.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {filteredPlans.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-200 bg-slate-50/50 p-4 transition hover:border-slate-300"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-sm font-semibold text-slate-900">
                              {item.device_serial}
                            </span>
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${STATUS_BADGE[item.status]}`}
                            >
                              {STATUS_LABEL[item.status]}
                            </span>
                            <select
                              value={item.priority}
                              disabled={busy}
                              onChange={(e) =>
                                handlePriorityChange(item, e.target.value as PlanPriority)
                              }
                              className={`rounded-full border px-2 py-0.5 text-[11px] font-medium uppercase ${PRIORITY_BADGE[item.priority]}`}
                            >
                              <option value="high">HIGH</option>
                              <option value="medium">MEDIUM</option>
                              <option value="low">LOW</option>
                            </select>
                          </div>
                          {(item.factory_name || item.line_name) && (
                            <p className="mt-1 text-xs text-slate-500">
                              {[item.factory_name, item.line_name].filter(Boolean).join(" • ")}
                            </p>
                          )}
                          {item.notes && (
                            <p className="mt-1.5 text-xs text-slate-700">{item.notes}</p>
                          )}
                          {item.assigned_to && (
                            <p className="mt-1 text-[11px] text-slate-500">
                              Teknisi: <span className="font-medium text-slate-700">{item.assigned_to}</span>
                            </p>
                          )}
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5">
                          {item.status === "planned" && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleStatusChange(item, "in_progress")}
                              className="inline-flex items-center gap-1 rounded-md bg-amber-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
                            >
                              <Play className="h-3 w-3" />
                              Mulai
                            </button>
                          )}
                          {item.status !== "done" && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleStatusChange(item, "done")}
                              className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                            >
                              <CheckCircle2 className="h-3 w-3" />
                              Selesai
                            </button>
                          )}
                          {item.status !== "skipped" && item.status !== "done" && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => handleStatusChange(item, "skipped")}
                              className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 disabled:opacity-50"
                              title="Lewati"
                            >
                              <SkipForward className="h-3 w-3" />
                            </button>
                          )}
                          <Link
                            href={`/repairs/new?mcid=${encodeURIComponent(item.device_serial)}`}
                            className="inline-flex items-center gap-1 rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100"
                          >
                            <Wrench className="h-3 w-3" />
                            Perbaiki
                          </Link>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleDelete(item)}
                            className="rounded-md p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                            title="Hapus dari plan"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right: Device & Ticket Picker */}
          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
              <h2 className="text-sm font-semibold text-slate-900">
                Pilih Device untuk Diperbaiki
              </h2>

              {/* Default options when adding */}
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Prioritas Default
                  </label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as PlanPriority)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  >
                    <option value="high">High (Urgent)</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Teknisi (opsional)
                  </label>
                  <input
                    type="text"
                    value={assignedTo}
                    onChange={(e) => setAssignedTo(e.target.value)}
                    placeholder="Nama teknisi"
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-500">
                  Catatan Perbaikan (opsional)
                </label>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Contoh: Cek sensor suhu / ganti kabel power"
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                />
              </div>

              {/* Tabs */}
              <div className="flex border-b border-slate-200 text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setPickerTab("devices")}
                  className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 ${
                    pickerTab === "devices"
                      ? "border-blue-600 text-blue-600"
                      : "border-transparent text-slate-500 hover:text-slate-800"
                  }`}
                >
                  <Cpu className="h-3.5 w-3.5" />
                  Devices ({devices.length})
                </button>
                <button
                  type="button"
                  onClick={() => setPickerTab("tickets")}
                  className={`inline-flex items-center gap-1.5 border-b-2 px-3 py-2 ${
                    pickerTab === "tickets"
                      ? "border-blue-600 text-blue-600"
                      : "border-transparent text-slate-500 hover:text-slate-800"
                  }`}
                >
                  <Ticket className="h-3.5 w-3.5" />
                  Open Tickets ({tickets.length})
                </button>
              </div>

              {/* Search */}
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Cari serial, MCID, factory, atau line..."
                  className="w-full rounded-lg border border-slate-300 py-1.5 pl-8 pr-3 text-xs"
                />
              </div>

              {/* List */}
              <div className="max-h-80 space-y-2 overflow-y-auto pr-1">
                {pickerTab === "devices" ? (
                  filteredDevices.length === 0 ? (
                    <p className="py-4 text-center text-xs text-slate-500">
                      Tidak ada device ditemukan.
                    </p>
                  ) : (
                    filteredDevices.map((d) => {
                      const serial = d.mcid || d.mac_address || d.id;
                      const alreadyPlanned = plannedSerials.has(serial.toLowerCase());
                      return (
                        <div
                          key={d.id}
                          className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2"
                        >
                          <div className="min-w-0">
                            <p className="truncate font-mono text-xs font-semibold text-slate-900">
                              {serial}
                            </p>
                            <p className="truncate text-[11px] text-slate-500">
                              {[d.factory_name, d.line_name, d.status].filter(Boolean).join(" • ")}
                            </p>
                          </div>
                          <button
                            type="button"
                            disabled={busy || alreadyPlanned}
                            onClick={() =>
                              handleAddToPlan({
                                device_serial: serial,
                                device_id: d.id,
                              })
                            }
                            className={`inline-flex shrink-0 items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium ${
                              alreadyPlanned
                                ? "bg-slate-100 text-slate-400"
                                : "bg-blue-600 text-white hover:bg-blue-700"
                            }`}
                          >
                            <Plus className="h-3 w-3" />
                            {alreadyPlanned ? "Terjadwal" : "Pilih"}
                          </button>
                        </div>
                      );
                    })
                  )
                ) : filteredTickets.length === 0 ? (
                  <p className="py-4 text-center text-xs text-slate-500">
                    Tidak ada tiket open.
                  </p>
                ) : (
                  filteredTickets.map((t) => {
                    const alreadyPlanned = plannedSerials.has(t.device_serial.toLowerCase());
                    const mappedPriority: PlanPriority =
                      t.severity === "critical" || t.severity === "high"
                        ? "high"
                        : t.severity === "low"
                          ? "low"
                          : "medium";
                    return (
                      <div
                        key={t.id}
                        className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-mono text-xs font-semibold text-slate-900">
                            {t.device_serial}{" "}
                            <span className="font-sans font-normal text-slate-500">
                              ({t.ticket_code})
                            </span>
                          </p>
                          <p className="truncate text-[11px] text-slate-500">{t.title}</p>
                        </div>
                        <button
                          type="button"
                          disabled={busy || alreadyPlanned}
                          onClick={() =>
                            handleAddToPlan({
                              device_serial: t.device_serial,
                              device_id: t.device_id,
                              ticket_id: t.id,
                              defaultNotes: t.title,
                              defaultPriority: mappedPriority,
                            })
                          }
                          className={`inline-flex shrink-0 items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium ${
                            alreadyPlanned
                              ? "bg-slate-100 text-slate-400"
                              : "bg-blue-600 text-white hover:bg-blue-700"
                          }`}
                        >
                          <Plus className="h-3 w-3" />
                          {alreadyPlanned ? "Terjadwal" : "Pilih"}
                        </button>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Manual fallback */}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleAddToPlan({ device_serial: manualSerial });
                }}
                className="flex gap-2 border-t border-slate-200 pt-3"
              >
                <input
                  type="text"
                  value={manualSerial}
                  onChange={(e) => setManualSerial(e.target.value)}
                  placeholder="Input serial manual (jika belum terdaftar)"
                  className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                />
                <button
                  type="submit"
                  disabled={busy || !manualSerial.trim()}
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-900 disabled:opacity-50"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Tambah
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
