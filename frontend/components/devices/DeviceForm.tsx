"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { DEVICE_STATUSES } from "@/lib/constants";
import type { Device, DeviceStatus, Factory, Line } from "@/lib/types";

export interface DeviceFormValues {
  mcid: string;
  mac_address: string;
  factory_id: string;
  line_id: string;
  status: DeviceStatus;
  notes: string;
}

interface DeviceFormProps {
  initialDevice?: Device | null;
  defaultMcid?: string;
  defaultMac?: string;
  submitLabel?: string;
  showIdentityAuditNotice?: boolean;
  onSubmit: (values: DeviceFormValues) => Promise<void>;
  onCancel?: () => void;
}

export function DeviceForm({
  initialDevice,
  defaultMcid = "",
  defaultMac = "",
  submitLabel = "Save Device",
  showIdentityAuditNotice = false,
  onSubmit,
  onCancel,
}: DeviceFormProps) {
  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);
  const [mcid, setMcid] = useState(initialDevice?.mcid ?? defaultMcid);
  const [macAddress, setMacAddress] = useState(initialDevice?.mac_address ?? defaultMac);
  const [factoryId, setFactoryId] = useState(initialDevice?.factory_id ?? "");
  const [lineId, setLineId] = useState(initialDevice?.line_id ?? "");
  const [status, setStatus] = useState<DeviceStatus>(initialDevice?.status ?? "active");
  const [notes, setNotes] = useState(initialDevice?.notes ?? "");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.listFactories().then((data) => {
      setFactories(data);
      if (!factoryId && data.length > 0 && !initialDevice) {
        setFactoryId(data[0].id);
      }
    }).catch(() => {
      setError("Failed to load factories.");
    });
  }, []);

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
    }).catch(() => {
      if (active) setError("Failed to load production lines.");
    });
    return () => {
      active = false;
    };
  }, [factoryId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!mcid.trim() && !macAddress.trim()) {
      setError("Provide at least one identifier: MCID or MAC Address.");
      return;
    }
    if (!factoryId || !lineId) {
      setError("Select both a Factory and a Production Line.");
      return;
    }
    setSubmitting(true);
    try {
      await onSubmit({
        mcid: mcid.trim(),
        mac_address: macAddress.trim(),
        factory_id: factoryId,
        line_id: lineId,
        status,
        notes: notes.trim(),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save device.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {showIdentityAuditNotice && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-3 text-xs text-blue-800">
          Changes to MCID or MAC Address are permanently recorded in the activity audit log.
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">
            MCID <span className="text-slate-400">(unique when present)</span>
          </label>
          <input
            type="text"
            value={mcid}
            onChange={(e) => setMcid(e.target.value)}
            placeholder="e.g. MCID001"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">
            MAC Address <span className="text-slate-400">(unique when present)</span>
          </label>
          <input
            type="text"
            value={macAddress}
            onChange={(e) => setMacAddress(e.target.value)}
            placeholder="e.g. AA:BB:CC:11:22:33"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">Factory *</label>
          <select
            value={factoryId}
            onChange={(e) => setFactoryId(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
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
          <label className="mb-1 block text-xs font-medium text-slate-700">Line *</label>
          <select
            value={lineId}
            onChange={(e) => setLineId(e.target.value)}
            required
            disabled={!factoryId || lines.length === 0}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          >
            <option value="">Select line...</option>
            {lines.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name} ({l.code})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">Device Status</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as DeviceStatus)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          >
            {DEVICE_STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label className="mb-1 block text-xs font-medium text-slate-700">Notes</label>
        <textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Optional notes (e.g. hardware exception reason if MCID or MAC is missing)"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
        />
      </div>

      <div className="flex items-center justify-end gap-3">
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? "Saving..." : submitLabel}
        </button>
      </div>
    </form>
  );
}
