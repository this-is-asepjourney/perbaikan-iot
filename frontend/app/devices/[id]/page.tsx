"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { History, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import type { Device } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { DeviceForm, type DeviceFormValues } from "@/components/devices/DeviceForm";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function DeviceDetailPage() {
  const params = useParams<{ id: string }>();
  const [device, setDevice] = useState<Device | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!params.id) return;
    api
      .getDevice(params.id)
      .then(setDevice)
      .catch((err) => setError(err instanceof Error ? err.message : "Device not found."));
  }, [params.id]);

  const handleUpdate = async (values: DeviceFormValues) => {
    if (!device) return;
    setSavedMsg(null);
    const updated = await api.updateDevice(device.id, {
      mcid: values.mcid || null,
      mac_address: values.mac_address || null,
      factory_id: values.factory_id,
      line_id: values.line_id,
      status: values.status,
      notes: values.notes || null,
    });
    setDevice(updated);
    setSavedMsg("Device updated successfully.");
  };

  return (
    <AppShell
      title={device ? device.mcid || device.mac_address || "Device Details" : "Device Details"}
      subtitle={device ? `${device.factory_name} / ${device.line_name}` : "Loading device..."}
      actions={
        device ? (
          <>
            <Link
              href={`/devices/${device.id}/history`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <History className="h-3.5 w-3.5" />
              Repair History ({device.repair_count})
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
      <div className="mx-auto max-w-2xl space-y-4">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {savedMsg && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
            {savedMsg}
          </div>
        )}

        {device && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-5 flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <p className="text-xs text-slate-500">Current Status</p>
                <div className="mt-1">
                  <StatusBadge status={device.status} kind="device" />
                </div>
              </div>
              <div className="text-right text-xs text-slate-500">
                <p>Total Repairs: <strong className="text-slate-900">{device.repair_count}</strong></p>
                <p>Updated: {new Date(device.updated_at).toLocaleString()}</p>
              </div>
            </div>

            <DeviceForm
              key={device.updated_at}
              initialDevice={device}
              submitLabel="Save Changes"
              showIdentityAuditNotice
              onSubmit={handleUpdate}
            />
          </div>
        )}
      </div>
    </AppShell>
  );
}
