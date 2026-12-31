import type { DeviceStatus, ProblemCategory, RepairStatus } from "./types";

export const PROBLEM_CATEGORIES: { value: ProblemCategory; label: string }[] = [
  { value: "hardware_failure", label: "Hardware Failure" },
  { value: "firmware_software", label: "Firmware / Software" },
  { value: "network_communication", label: "Network / Communication" },
  { value: "power_supply", label: "Power Supply" },
  { value: "sensor_failure", label: "Sensor Failure" },
  { value: "physical_damage", label: "Physical Damage" },
  { value: "other", label: "Other" },
];

export const REPAIR_STATUSES: { value: RepairStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
  { value: "need_replacement", label: "Need Replacement" },
  { value: "cancelled", label: "Cancelled" },
];

export const ACTIVE_REPAIR_STATUSES = REPAIR_STATUSES.filter((s) => s.value !== "cancelled");

export const DEVICE_STATUSES: { value: DeviceStatus; label: string }[] = [
  { value: "active", label: "Active" },
  { value: "under_repair", label: "Under Repair" },
  { value: "inactive", label: "Inactive" },
  { value: "retired", label: "Retired" },
  { value: "decommissioned", label: "Decommissioned" },
];

export const PROBLEM_CATEGORY_LABELS: Record<string, string> = Object.fromEntries(
  PROBLEM_CATEGORIES.map((c) => [c.value, c.label])
);

export const REPAIR_STATUS_LABELS: Record<string, string> = Object.fromEntries(
  REPAIR_STATUSES.map((s) => [s.value, s.label])
);

export const DEVICE_STATUS_LABELS: Record<string, string> = Object.fromEntries(
  DEVICE_STATUSES.map((s) => [s.value, s.label])
);

export const STATUS_BADGE_STYLES: Record<string, string> = {
  pending: "bg-amber-100 text-amber-800 border-amber-200",
  in_progress: "bg-blue-100 text-blue-800 border-blue-200",
  completed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  failed: "bg-red-100 text-red-800 border-red-200",
  need_replacement: "bg-purple-100 text-purple-800 border-purple-200",
  cancelled: "bg-slate-200 text-slate-600 border-slate-300",
  active: "bg-emerald-100 text-emerald-800 border-emerald-200",
  under_repair: "bg-amber-100 text-amber-800 border-amber-200",
  inactive: "bg-slate-100 text-slate-700 border-slate-200",
  retired: "bg-slate-200 text-slate-600 border-slate-300",
  decommissioned: "bg-red-100 text-red-700 border-red-200",
  open: "bg-red-100 text-red-800 border-red-200",
  waiting_part: "bg-amber-100 text-amber-800 border-amber-200",
  resolved: "bg-emerald-100 text-emerald-800 border-emerald-200",
  closed: "bg-slate-200 text-slate-700 border-slate-300",
  scheduled: "bg-blue-100 text-blue-800 border-blue-200",
  due: "bg-amber-100 text-amber-800 border-amber-200",
  overdue: "bg-red-100 text-red-800 border-red-200",
  paused: "bg-slate-200 text-slate-600 border-slate-300",
};

export const TICKET_SEVERITY_STYLES: Record<string, string> = {
  low: "bg-slate-100 text-slate-700 border-slate-200",
  medium: "bg-blue-100 text-blue-800 border-blue-200",
  high: "bg-amber-100 text-amber-800 border-amber-200",
  critical: "bg-red-100 text-red-800 border-red-200",
};

export const TICKET_STATUSES = [
  { value: "open", label: "Open" },
  { value: "in_progress", label: "In Progress" },
  { value: "waiting_part", label: "Waiting Part" },
  { value: "resolved", label: "Resolved" },
  { value: "closed", label: "Closed" },
] as const;

export const TICKET_SEVERITIES = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
] as const;

export const TICKET_SOURCE_GROUPS = [
  { value: "eternal", label: "Eternal ESP32" },
  { value: "pt", label: "PT Industrial" },
  { value: "sysctrl", label: "SysCtrl" },
  { value: "aaron", label: "Aaron Brain" },
  { value: "manual", label: "Manual" },
] as const;
