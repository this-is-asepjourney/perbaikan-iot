"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Ban, Edit3, History, Upload } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { PROBLEM_CATEGORY_LABELS } from "@/lib/constants";
import type { PhotoType, Repair } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";
import { ProtectedPhoto } from "@/components/repairs/ProtectedPhoto";

export default function RepairDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, isAdmin, settings } = useAuth();
  const [repair, setRepair] = useState<Repair | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState<PhotoType | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [cancelling, setCancelling] = useState(false);

  const loadRepair = useCallback(() => {
    if (!params.id) return;
    api
      .getRepair(params.id)
      .then(setRepair)
      .catch((err) => setError(err instanceof Error ? err.message : "Repair record not found."));
  }, [params.id]);

  useEffect(() => {
    loadRepair();
  }, [loadRepair]);

  const canEdit =
    repair !== null &&
    !repair.is_cancelled &&
    (isAdmin ||
      repair.technician_id === user?.id ||
      (settings?.allow_technician_edit_any_repair ?? false));

  const handleUpload = async (photoType: PhotoType, file: File | null) => {
    if (!repair || !file) return;
    setUploading(photoType);
    setError(null);
    try {
      await api.uploadRepairPhoto(repair.id, photoType, file);
      loadRepair();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Photo upload failed.");
    } finally {
      setUploading(null);
    }
  };

  const handleCancel = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!repair || !cancelReason.trim()) return;
    setCancelling(true);
    setError(null);
    try {
      const updated = await api.cancelRepair(repair.id, cancelReason.trim());
      setRepair(updated);
      setCancelOpen(false);
      setCancelReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed.");
    } finally {
      setCancelling(false);
    }
  };

  const beforePhotos = repair?.photos.filter((p) => p.photo_type === "before") ?? [];
  const afterPhotos = repair?.photos.filter((p) => p.photo_type === "after") ?? [];

  return (
    <AppShell
      title={repair ? `Repair ${repair.repair_code}` : "Repair Details"}
      subtitle={repair ? `${repair.repair_date} · ${repair.factory_name} / ${repair.line_name}` : "Loading..."}
      actions={
        repair ? (
          <>
            <Link
              href={`/devices/${repair.device_id}/history`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <History className="h-3.5 w-3.5" />
              Device History
            </Link>
            {canEdit && (
              <Link
                href={`/repairs/${repair.id}/edit`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700"
              >
                <Edit3 className="h-3.5 w-3.5" />
                Edit Repair
              </Link>
            )}
          </>
        ) : undefined
      }
    >
      <div className="mx-auto max-w-4xl space-y-6">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {repair && (
          <>
            {repair.is_cancelled && (
              <div className="flex items-start gap-2 rounded-xl border border-slate-300 bg-slate-100 p-4 text-sm text-slate-700">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-slate-600" />
                <div>
                  <p className="font-semibold">This repair record has been cancelled (preserved for audit).</p>
                  {repair.cancelled_reason && (
                    <p className="mt-0.5 text-xs">Reason: {repair.cancelled_reason}</p>
                  )}
                </div>
              </div>
            )}

            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <p className="text-xs text-slate-500">Status</p>
                  <div className="mt-1">
                    <StatusBadge status={repair.status} />
                  </div>
                </div>
                <div className="text-right text-xs text-slate-500">
                  <p>
                    Technician:{" "}
                    <strong className="text-slate-900">
                      {repair.technician_name || repair.technician_username}
                    </strong>
                  </p>
                  <p>Recorded: {new Date(repair.created_at).toLocaleString()}</p>
                </div>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-sm">
                <div>
                  <p className="text-xs text-slate-500">MCID</p>
                  <Link
                    href={`/devices/${repair.device_id}`}
                    className="font-mono font-semibold text-blue-600 hover:underline"
                  >
                    {repair.mcid || "—"}
                  </Link>
                </div>
                <div>
                  <p className="text-xs text-slate-500">MAC Address</p>
                  <p className="font-mono font-medium text-slate-900">{repair.mac_address || "—"}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Factory / Line</p>
                  <p className="font-medium text-slate-900">
                    {repair.factory_name} / {repair.line_name}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Problem Category</p>
                  <p className="font-medium text-slate-900">
                    {PROBLEM_CATEGORY_LABELS[repair.problem_category] ?? repair.problem_category}
                  </p>
                </div>
              </div>

              <div className="mt-6 grid gap-5 border-t border-slate-100 pt-5 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Problem Description
                  </p>
                  <p className="mt-1.5 whitespace-pre-wrap text-sm text-slate-800">{repair.problem}</p>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Repair Action
                  </p>
                  <p className="mt-1.5 whitespace-pre-wrap text-sm text-slate-800">
                    {repair.repair_action || "—"}
                  </p>
                </div>
              </div>

              {repair.component_replaced && (
                <div className="mt-4 border-t border-slate-100 pt-4 text-sm">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Component Replaced:{" "}
                  </span>
                  <span className="font-medium text-slate-900">{repair.component_replaced}</span>
                </div>
              )}
            </div>

            {/* Photos */}
            <div className="grid gap-6 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-slate-900">
                    Before Repair Photos ({beforePhotos.length})
                  </h2>
                  {!repair.is_cancelled && (
                    <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">
                      <Upload className="h-3.5 w-3.5" />
                      {uploading === "before" ? "Uploading..." : "Add Photo"}
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        capture="environment"
                        className="sr-only"
                        disabled={uploading !== null}
                        onChange={(e) => {
                          handleUpload("before", e.target.files?.[0] ?? null);
                          e.target.value = "";
                        }}
                      />
                    </label>
                  )}
                </div>
                {beforePhotos.length === 0 ? (
                  <p className="rounded-lg bg-slate-50 py-8 text-center text-xs text-slate-400">
                    No before-repair photos uploaded.
                  </p>
                ) : (
                  <div className="grid gap-3">
                    {beforePhotos.map((p) => (
                      <ProtectedPhoto key={p.id} photo={p} />
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-slate-900">
                    After Repair Photos ({afterPhotos.length})
                  </h2>
                  {!repair.is_cancelled && (
                    <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">
                      <Upload className="h-3.5 w-3.5" />
                      {uploading === "after" ? "Uploading..." : "Add Photo"}
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        capture="environment"
                        className="sr-only"
                        disabled={uploading !== null}
                        onChange={(e) => {
                          handleUpload("after", e.target.files?.[0] ?? null);
                          e.target.value = "";
                        }}
                      />
                    </label>
                  )}
                </div>
                {afterPhotos.length === 0 ? (
                  <p className="rounded-lg bg-slate-50 py-8 text-center text-xs text-slate-400">
                    No after-repair photos uploaded.
                  </p>
                ) : (
                  <div className="grid gap-3">
                    {afterPhotos.map((p) => (
                      <ProtectedPhoto key={p.id} photo={p} />
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Admin Soft Cancellation */}
            {isAdmin && !repair.is_cancelled && (
              <div className="rounded-xl border border-red-200 bg-white p-5 shadow-sm">
                {!cancelOpen ? (
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">Cancel Repair Record</p>
                      <p className="text-xs text-slate-500">
                        Records are soft-cancelled (never permanently deleted) to preserve history.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setCancelOpen(true)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 px-3 py-2 text-xs font-medium text-red-700 hover:bg-red-50"
                    >
                      <Ban className="h-3.5 w-3.5" />
                      Cancel Record
                    </button>
                  </div>
                ) : (
                  <form onSubmit={handleCancel} className="space-y-3">
                    <label className="block text-xs font-medium text-slate-700">
                      Cancellation Reason (required)
                    </label>
                    <textarea
                      rows={2}
                      required
                      minLength={3}
                      value={cancelReason}
                      onChange={(e) => setCancelReason(e.target.value)}
                      placeholder="Explain why this repair record is being cancelled..."
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setCancelOpen(false)}
                        className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        Keep Record
                      </button>
                      <button
                        type="submit"
                        disabled={cancelling}
                        className="rounded-lg bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700 disabled:opacity-50"
                      >
                        {cancelling ? "Cancelling..." : "Confirm Cancellation"}
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
