"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, History, PlusCircle, Upload } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ACTIVE_REPAIR_STATUSES, PROBLEM_CATEGORIES } from "@/lib/constants";
import type { ParsedScanPayload } from "@/lib/scannerParser";
import type {
  ActiveRepairStatus,
  Device,
  Factory,
  Line,
  ProblemCategory,
  RecentRepairBrief,
} from "@/lib/types";
import { DeviceScanner } from "@/components/scanner/DeviceScanner";
import { DeviceForm, type DeviceFormValues } from "@/components/devices/DeviceForm";
import { StatusBadge } from "@/components/common/StatusBadge";

export function RepairForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, settings, isAdmin } = useAuth();

  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);

  // Device lookup state
  const [lookingUp, setLookingUp] = useState(false);
  const [lookupAttempted, setLookupAttempted] = useState(false);
  const [lastQuery, setLastQuery] = useState<{ mcid?: string; mac_address?: string }>({});
  const [device, setDevice] = useState<Device | null>(null);
  const [recentRepairs, setRecentRepairs] = useState<RecentRepairBrief[]>([]);
  const [showRegisterForm, setShowRegisterForm] = useState(false);

  // Repair form fields (Blueprint Section 8)
  const [factoryId, setFactoryId] = useState("");
  const [lineId, setLineId] = useState("");
  const [confirmRelocation, setConfirmRelocation] = useState(false);
  const [repairDate, setRepairDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [problemCategory, setProblemCategory] = useState<ProblemCategory>("hardware_failure");
  const [problem, setProblem] = useState("");
  const [repairAction, setRepairAction] = useState("");
  const [componentReplaced, setComponentReplaced] = useState("");
  const [status, setStatus] = useState<ActiveRepairStatus>("pending");
  const [confirmCompleted, setConfirmCompleted] = useState(false);

  // Photo uploads
  const [beforeFile, setBeforeFile] = useState<File | null>(null);
  const [afterFile, setAfterFile] = useState<File | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const canRegister = isAdmin || (settings?.allow_technician_device_registration ?? true);
  const requireBeforePhoto = settings?.require_photo_before ?? false;

  useEffect(() => {
    api.listFactories().then(setFactories).catch(() => {});
  }, []);

  // Preload device when navigated with ?deviceId=...
  useEffect(() => {
    const preDeviceId = searchParams.get("deviceId");
    if (!preDeviceId) return;
    setLookingUp(true);
    Promise.all([api.getDevice(preDeviceId), api.getDeviceRepairs(preDeviceId)])
      .then(([dev, repairs]) => {
        setDevice(dev);
        setFactoryId(dev.factory_id);
        setLineId(dev.line_id);
        setLookupAttempted(true);
        setRecentRepairs(
          repairs.slice(0, 5).map((r) => ({
            id: r.id,
            repair_code: r.repair_code,
            repair_date: r.repair_date,
            problem_category: r.problem_category,
            problem: r.problem,
            repair_action: r.repair_action,
            status: r.status,
            technician_username: r.technician_username,
            photo_count: r.photos.length,
          }))
        );
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load device."))
      .finally(() => setLookingUp(false));
  }, [searchParams]);

  useEffect(() => {
    if (!factoryId) {
      setLines([]);
      setLineId("");
      return;
    }
    let active = true;
    api.listLines(factoryId).then((data) => {
      if (!active) return;
      setLines(data);
      setLineId((prev) => {
        if (prev && data.some((l) => l.id === prev)) return prev;
        return data[0]?.id ?? "";
      });
    }).catch(() => {});
    return () => {
      active = false;
    };
  }, [factoryId]);

  const handleScan = useCallback(async (payload: ParsedScanPayload) => {
    setError(null);
    setLookingUp(true);
    setShowRegisterForm(false);
    setLastQuery({ mcid: payload.mcid, mac_address: payload.mac_address });
    try {
      const res = await api.lookupDevice({
        mcid: payload.mcid,
        mac_address: payload.mac_address,
        q: !payload.mcid && !payload.mac_address ? payload.raw : undefined,
      });
      setLookupAttempted(true);
      if (res.found && res.device) {
        setDevice(res.device);
        setFactoryId(res.device.factory_id);
        setLineId(res.device.line_id);
        setConfirmRelocation(false);
        setRecentRepairs(res.recent_repairs);
      } else {
        setDevice(null);
        setRecentRepairs([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Device lookup failed.");
    } finally {
      setLookingUp(false);
    }
  }, []);

  const handleInlineRegister = async (values: DeviceFormValues) => {
    const created = await api.registerDevice({
      mcid: values.mcid || null,
      mac_address: values.mac_address || null,
      factory_id: values.factory_id,
      line_id: values.line_id,
      status: values.status,
      notes: values.notes || null,
    });
    setDevice(created);
    setFactoryId(created.factory_id);
    setLineId(created.line_id);
    setConfirmRelocation(false);
    setRecentRepairs([]);
    setShowRegisterForm(false);
    setError(null);
  };

  const locationChanged =
    device !== null && (factoryId !== device.factory_id || lineId !== device.line_id);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!device) {
      setError("Please scan, find, or register a device first.");
      return;
    }
    if (!factoryId || !lineId) {
      setError("Confirm both Factory and Line.");
      return;
    }
    if (locationChanged && !confirmRelocation) {
      setError("Check the confirmation box to update the device's registered location.");
      return;
    }
    if (requireBeforePhoto && !beforeFile) {
      setError("A before-repair photo is required by system policy.");
      return;
    }
    if (!problem.trim()) {
      setError("Enter a problem description.");
      return;
    }
    if (status === "completed") {
      if (!repairAction.trim()) {
        setError("Enter the repair action performed before marking as Completed.");
        return;
      }
      if (!confirmCompleted) {
        setError("Please confirm the repair result before marking status as Completed.");
        return;
      }
    }

    setSubmitting(true);
    try {
      const created = await api.createRepair({
        device_id: device.id,
        factory_id: factoryId,
        line_id: lineId,
        update_device_location: locationChanged ? confirmRelocation : false,
        repair_date: repairDate,
        problem_category: problemCategory,
        problem: problem.trim(),
        repair_action: repairAction.trim(),
        component_replaced: componentReplaced.trim() || null,
        status,
      });

      const uploadTasks: Promise<unknown>[] = [];
      if (beforeFile) {
        uploadTasks.push(api.uploadRepairPhoto(created.id, "before", beforeFile));
      }
      if (afterFile) {
        uploadTasks.push(api.uploadRepairPhoto(created.id, "after", afterFile));
      }
      if (uploadTasks.length > 0) {
        await Promise.all(uploadTasks);
      }

      router.push(`/repairs/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit repair record.");
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Section 1: Device Identification */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
            1
          </span>
          <h2 className="text-base font-semibold text-slate-900">Device Identification</h2>
        </div>

        <DeviceScanner onScan={handleScan} disabled={lookingUp} />

        {lookingUp && (
          <p className="mt-4 text-sm text-slate-500">Searching device registry...</p>
        )}

        {lookupAttempted && !lookingUp && device && (
          <div className="mt-5 space-y-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  <p className="text-sm font-semibold text-emerald-900">Device Found</p>
                  <StatusBadge status={device.status} kind="device" />
                </div>
                <div className="mt-2 grid gap-x-6 gap-y-1 text-xs text-slate-700 sm:grid-cols-2">
                  <p>
                    <span className="text-slate-500">MCID:</span>{" "}
                    <span className="font-mono font-semibold">{device.mcid || "—"}</span>
                  </p>
                  <p>
                    <span className="text-slate-500">MAC:</span>{" "}
                    <span className="font-mono font-semibold">{device.mac_address || "—"}</span>
                  </p>
                  <p>
                    <span className="text-slate-500">Registered Location:</span>{" "}
                    {device.factory_name} / {device.line_name}
                  </p>
                  <p>
                    <span className="text-slate-500">Total Repairs:</span> {device.repair_count}
                  </p>
                </div>
              </div>
              <Link
                href={`/devices/${device.id}/history`}
                className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-3 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-50"
              >
                <History className="h-3.5 w-3.5" />
                Full History
              </Link>
            </div>

            {recentRepairs.length > 0 && (
              <div className="border-t border-emerald-200 pt-3">
                <p className="mb-2 text-xs font-semibold text-emerald-900">Recent Repair History</p>
                <div className="space-y-1.5">
                  {recentRepairs.map((r) => (
                    <div
                      key={r.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-semibold text-slate-700">{r.repair_code}</span>
                        <span className="mx-2 text-slate-300">|</span>
                        <span className="text-slate-600">{r.repair_date}</span>
                        <span className="mx-2 text-slate-300">|</span>
                        <span className="text-slate-800">{r.problem}</span>
                      </div>
                      <StatusBadge status={r.status} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {lookupAttempted && !lookingUp && !device && (
          <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-amber-900">Device Not Found</p>
                <p className="text-xs text-amber-800">
                  No registered device matched MCID={lastQuery.mcid || "—"} / MAC=
                  {lastQuery.mac_address || "—"}.
                </p>
              </div>
              {canRegister ? (
                <button
                  type="button"
                  onClick={() => setShowRegisterForm((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-700"
                >
                  <PlusCircle className="h-3.5 w-3.5" />
                  {showRegisterForm ? "Hide Form" : "Register New Device"}
                </button>
              ) : (
                <p className="text-xs font-medium text-amber-900">
                  Contact an Administrator to register new devices.
                </p>
              )}
            </div>

            {showRegisterForm && canRegister && (
              <div className="mt-4 rounded-lg border border-amber-200 bg-white p-4">
                <DeviceForm
                  defaultMcid={lastQuery.mcid}
                  defaultMac={lastQuery.mac_address}
                  submitLabel="Register & Select Device"
                  onSubmit={handleInlineRegister}
                  onCancel={() => setShowRegisterForm(false)}
                />
              </div>
            )}
          </div>
        )}

        {device && (
          <div className="mt-5 grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Confirm Factory *
              </label>
              <select
                value={factoryId}
                onChange={(e) => setFactoryId(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Select factory...</option>
                {factories.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({f.code})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Confirm Line *
              </label>
              <select
                value={lineId}
                onChange={(e) => setLineId(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Select line...</option>
                {lines.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.name} ({l.code})
                  </option>
                ))}
              </select>
            </div>

            {locationChanged && (
              <label className="sm:col-span-2 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <input
                  type="checkbox"
                  checked={confirmRelocation}
                  onChange={(e) => setConfirmRelocation(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600"
                />
                <span>
                  Update this device&apos;s registered location from{" "}
                  <strong>
                    {device.factory_name} / {device.line_name}
                  </strong>{" "}
                  to the newly selected Factory and Line.
                </span>
              </label>
            )}
          </div>
        )}
      </section>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Section 2: Repair Documentation */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
              2
            </span>
            <h2 className="text-base font-semibold text-slate-900">Repair Documentation</h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Repair Date *</label>
              <input
                type="date"
                value={repairDate}
                onChange={(e) => setRepairDate(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Problem Category *
              </label>
              <select
                value={problemCategory}
                onChange={(e) => setProblemCategory(e.target.value as ProblemCategory)}
                required
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {PROBLEM_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="mt-4">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Problem Description *
            </label>
            <textarea
              rows={3}
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
              required
              placeholder="Describe the observed symptom or fault..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div className="mt-4">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Photo Before Repair {requireBeforePhoto ? "*" : "(recommended)"}
            </label>
            <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600 hover:bg-slate-100">
              <Upload className="h-4 w-4 shrink-0 text-slate-500" />
              <span className="truncate">
                {beforeFile ? beforeFile.name : "Capture or select JPEG / PNG / WEBP image"}
              </span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                capture="environment"
                className="sr-only"
                onChange={(e) => setBeforeFile(e.target.files?.[0] ?? null)}
              />
            </label>
          </div>
        </section>

        {/* Section 3: Repair Action */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
              3
            </span>
            <h2 className="text-base font-semibold text-slate-900">Repair Action</h2>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Repair Action {status === "completed" ? "*" : "(required before Completed)"}
            </label>
            <textarea
              rows={3}
              value={repairAction}
              onChange={(e) => setRepairAction(e.target.value)}
              placeholder="Describe troubleshooting steps and repair action performed..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Component Replaced (optional)
              </label>
              <input
                type="text"
                value={componentReplaced}
                onChange={(e) => setComponentReplaced(e.target.value)}
                placeholder="e.g. 24V PSU Module"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Technician (from session)
              </label>
              <input
                type="text"
                value={user?.full_name ? `${user.full_name} (${user.username})` : user?.username ?? ""}
                readOnly
                className="w-full rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-sm text-slate-600"
              />
            </div>
          </div>

          <div className="mt-4">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Photo After Repair (optional)
            </label>
            <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600 hover:bg-slate-100">
              <Upload className="h-4 w-4 shrink-0 text-slate-500" />
              <span className="truncate">
                {afterFile ? afterFile.name : "Capture or select JPEG / PNG / WEBP image"}
              </span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                capture="environment"
                className="sr-only"
                onChange={(e) => setAfterFile(e.target.files?.[0] ?? null)}
              />
            </label>
          </div>
        </section>

        {/* Section 4: Repair Status */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
              4
            </span>
            <h2 className="text-base font-semibold text-slate-900">Repair Status</h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Status *</label>
              <select
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value as ActiveRepairStatus);
                  setConfirmCompleted(false);
                }}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {ACTIVE_REPAIR_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {status === "completed" && (
            <label className="mt-4 flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
              <input
                type="checkbox"
                checked={confirmCompleted}
                onChange={(e) => setConfirmCompleted(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-slate-300 text-emerald-600"
              />
              <span>
                I confirm the repair result has been tested and the device is ready for service.
              </span>
            </label>
          )}
        </section>

        <div className="flex items-center justify-end gap-3">
          <Link
            href="/repairs"
            className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting || !device}
            className="rounded-lg bg-blue-600 px-6 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {submitting ? "Submitting Repair..." : "Submit Repair Record"}
          </button>
        </div>
      </form>
    </div>
  );
}
