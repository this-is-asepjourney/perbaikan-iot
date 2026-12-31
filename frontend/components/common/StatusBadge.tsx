"use client";

import { STATUS_BADGE_STYLES, DEVICE_STATUS_LABELS, REPAIR_STATUS_LABELS } from "@/lib/constants";

interface StatusBadgeProps {
  status: string;
  kind?: "repair" | "device";
}

export function StatusBadge({ status, kind = "repair" }: StatusBadgeProps) {
  const style = STATUS_BADGE_STYLES[status] ?? "bg-slate-100 text-slate-700 border-slate-200";
  const label =
    kind === "device"
      ? DEVICE_STATUS_LABELS[status] ?? status
      : REPAIR_STATUS_LABELS[status] ?? status;

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ${style}`}
    >
      {label}
    </span>
  );
}
