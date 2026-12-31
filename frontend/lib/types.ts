export type UserRole = "admin" | "technician";

export type DeviceStatus =
  | "active"
  | "under_repair"
  | "inactive"
  | "retired"
  | "decommissioned";

export type ProblemCategory =
  | "hardware_failure"
  | "firmware_software"
  | "network_communication"
  | "power_supply"
  | "sensor_failure"
  | "physical_damage"
  | "other";

export type RepairStatus =
  | "pending"
  | "in_progress"
  | "completed"
  | "failed"
  | "need_replacement"
  | "cancelled";

export type ActiveRepairStatus = Exclude<RepairStatus, "cancelled">;

export type PhotoType = "before" | "after";

export interface User {
  id: string;
  username: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Factory {
  id: string;
  name: string;
  code: string;
  created_at: string;
  line_count: number;
}

export interface Line {
  id: string;
  factory_id: string;
  name: string;
  code: string;
  created_at: string;
}

export interface Device {
  id: string;
  mcid: string | null;
  mac_address: string | null;
  factory_id: string;
  factory_name: string;
  factory_code: string;
  line_id: string;
  line_name: string;
  line_code: string;
  status: DeviceStatus;
  notes: string | null;
  repair_count: number;
  created_at: string;
  updated_at: string;
}

export interface RecentRepairBrief {
  id: string;
  repair_code: string;
  repair_date: string;
  problem_category: ProblemCategory;
  problem: string;
  repair_action: string;
  status: RepairStatus;
  technician_username: string;
  photo_count: number;
}

export interface DeviceLookupResponse {
  found: boolean;
  device: Device | null;
  recent_repairs: RecentRepairBrief[];
}

export interface RepairPhoto {
  id: string;
  repair_id: string;
  photo_type: PhotoType;
  original_filename: string;
  content_type: string;
  file_size: number;
  storage_backend?: string;
  minio_bucket?: string | null;
  object_key?: string | null;
  external_url?: string | null;
  download_url: string;
  created_at: string;
}

export interface Repair {
  id: string;
  repair_code: string;
  device_id: string;
  mcid: string | null;
  mac_address: string | null;
  factory_id: string;
  factory_name: string;
  factory_code: string;
  line_id: string;
  line_name: string;
  line_code: string;
  technician_id: string;
  technician_username: string;
  technician_name: string | null;
  repair_date: string;
  problem_category: ProblemCategory;
  problem: string;
  repair_action: string;
  component_replaced: string | null;
  status: RepairStatus;
  is_cancelled: boolean;
  cancelled_reason: string | null;
  photos: RepairPhoto[];
  created_at: string;
  updated_at: string;
}

export interface FactoryRepairCount {
  factory_id: string;
  factory_name: string;
  factory_code: string;
  repair_count: number;
}

export interface LineRepairCount {
  factory_id: string;
  factory_name: string;
  line_id: string;
  line_name: string;
  line_code: string;
  repair_count: number;
}

export interface DailyTrendPoint {
  date: string;
  incoming_repairs: number;
  completed_repairs: number;
  net_change: number;
}

export interface DashboardSummary {
  total_devices: number;
  total_repairs: number;
  completed_repairs: number;
  pending_repairs: number;
  in_progress_repairs: number;
  failed_repairs: number;
  need_replacement_repairs: number;
  repairs_by_factory: FactoryRepairCount[];
  repairs_by_line: LineRepairCount[];
  daily_trends?: DailyTrendPoint[];
  recent_repairs: Repair[];
}

export interface ActivityLog {
  id: string;
  user_id: string | null;
  username: string | null;
  action: string;
  entity_type: string | null;
  entity_id: string | null;
  description: string;
  created_at: string;
}

export interface SystemSettings {
  allow_technician_device_registration: boolean;
  require_photo_before: boolean;
  allow_technician_edit_any_repair: boolean;
}

export interface RepairFilterParams {
  start_date?: string;
  end_date?: string;
  factory_id?: string;
  line_id?: string;
  status?: string;
  problem_category?: string;
  mcid?: string;
  mac_address?: string;
  search?: string;
  include_cancelled?: boolean;
}

// --- Homelab × Aaron Core v3.5 Types ---

export type TicketSourceGroup = "eternal" | "pt" | "sysctrl" | "manual" | "aaron";
export type TicketSeverity = "low" | "medium" | "high" | "critical";
export type TicketStatus = "open" | "in_progress" | "waiting_part" | "resolved" | "closed";
export type TicketActionType = "created" | "status_change" | "note" | "part_replaced" | "photo_added";
export type MaintenanceStatus = "scheduled" | "due" | "overdue" | "paused";

export interface TicketLog {
  id: number;
  ticket_id: number;
  actor: string;
  action_type: TicketActionType;
  old_status: string;
  new_status: string;
  message: string;
  created_at: string;
}

export interface TicketEvidence {
  filename: string;
  content_type?: string;
  size?: number;
  storage_backend?: string;
  bucket?: string;
  object_key?: string;
  url?: string;
  path?: string;
}

export interface RepairTicket {
  id: number;
  ticket_code: string;
  device_serial: string;
  device_id: string | null;
  linked_repair_id: string | null;
  source_group: string;
  source_rule: string;
  severity: TicketSeverity;
  status: TicketStatus;
  title: string;
  description: string;
  diagnosis: string;
  resolution: string;
  assigned_to: string;
  reported_by: string;
  evidence_urls: TicketEvidence[];
  metadata: Record<string, unknown>;
  opened_at: string;
  resolved_at: string | null;
  updated_at: string;
  logs: TicketLog[];
}

export interface DeviceMaintenance {
  id: number;
  device_serial: string;
  task_name: string;
  interval_days: number;
  last_done_at: string | null;
  next_due_at: string;
  assigned_to: string;
  status: MaintenanceStatus;
  effective_status: MaintenanceStatus;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface AaronStatus {
  configured: boolean;
  reachable: boolean;
  base_url: string;
  mqtt_prefix: string;
  minio_bucket: string;
  photo_storage_mode: string;
  webhook_secret_enabled: boolean;
  server_pulse: Record<string, unknown> | null;
  error: string | null;
}

export interface AaronLiveDevices {
  eternal: unknown;
  pt_industrial: unknown;
  errors: string[];
}

export interface AaronBackupResult {
  ok: boolean;
  database_name: string;
  engine: string;
  result: Record<string, unknown>;
}

export type PlanPriority = "high" | "medium" | "low";
export type PlanStatus = "planned" | "in_progress" | "done" | "skipped";

export interface RepairPlanItem {
  id: number;
  plan_date: string;
  device_serial: string;
  device_id: string | null;
  ticket_id: number | null;
  priority: PlanPriority;
  status: PlanStatus;
  assigned_to: string;
  notes: string;
  created_by: string;
  created_at: string;
  updated_at: string;
  device_status: string | null;
  factory_name: string | null;
  line_name: string | null;
}
