import type {
  AaronBackupResult,
  AaronLiveDevices,
  AaronStatus,
  ActiveRepairStatus,
  ActivityLog,
  DashboardSummary,
  Device,
  DeviceLookupResponse,
  DeviceMaintenance,
  DeviceStatus,
  Factory,
  Line,
  MaintenanceStatus,
  PhotoType,
  PlanPriority,
  PlanStatus,
  ProblemCategory,
  Repair,
  RepairFilterParams,
  RepairPhoto,
  RepairPlanItem,
  RepairTicket,
  SystemSettings,
  TicketActionType,
  TicketLog,
  TicketSeverity,
  TicketSourceGroup,
  TicketStatus,
  TokenResponse,
  User,
  UserRole,
} from "./types";

const API_BASE = "/api/v1";
const TOKEN_KEY = "iot_repair_token";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_KEY);
  }
}

function buildQuery(params: object): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params as Record<string, unknown>)) {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (response.status === 401 && path !== "/auth/login") {
    setStoredToken(null);
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw new ApiError("Session expired. Please sign in again.", 401);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail.length > 0) {
        message = data.detail.map((item: { msg?: string }) => item.msg || "Invalid value").join("; ");
      }
    } catch {
      // Keep default message
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  // Auth
  login: (username: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  getMe: () => request<User>("/auth/me"),

  // Dashboard
  getDashboardSummary: () => request<DashboardSummary>("/dashboard/summary"),

  // Factories & Lines
  listFactories: () => request<Factory[]>("/factories"),
  createFactory: (payload: { name: string; code: string }) =>
    request<Factory>("/factories", { method: "POST", body: JSON.stringify(payload) }),
  updateFactory: (id: string, payload: { name?: string; code?: string }) =>
    request<Factory>(`/factories/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  listLines: (factoryId: string) => request<Line[]>(`/factories/${factoryId}/lines`),
  createLine: (factoryId: string, payload: { name: string; code: string }) =>
    request<Line>(`/factories/${factoryId}/lines`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateLine: (factoryId: string, lineId: string, payload: { name?: string; code?: string }) =>
    request<Line>(`/factories/${factoryId}/lines/${lineId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  // Devices
  listDevices: (params: {
    search?: string;
    factory_id?: string;
    line_id?: string;
    status?: string;
  } = {}) => request<Device[]>(`/devices${buildQuery(params)}`),
  lookupDevice: (params: { mcid?: string; mac_address?: string; q?: string }) =>
    request<DeviceLookupResponse>(`/devices/lookup${buildQuery(params)}`),
  getDevice: (id: string) => request<Device>(`/devices/${id}`),
  registerDevice: (payload: {
    mcid?: string | null;
    mac_address?: string | null;
    factory_id: string;
    line_id: string;
    status?: DeviceStatus;
    notes?: string | null;
  }) => request<Device>("/devices", { method: "POST", body: JSON.stringify(payload) }),
  updateDevice: (
    id: string,
    payload: {
      mcid?: string | null;
      mac_address?: string | null;
      factory_id?: string;
      line_id?: string;
      status?: DeviceStatus;
      notes?: string | null;
    }
  ) => request<Device>(`/devices/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  getDeviceRepairs: (id: string, includeCancelled = false) =>
    request<Repair[]>(`/devices/${id}/repairs${buildQuery({ include_cancelled: includeCancelled })}`),

  // Repairs
  listRepairs: (params: RepairFilterParams = {}) =>
    request<Repair[]>(`/repairs${buildQuery(params)}`),
  getRepair: (id: string) => request<Repair>(`/repairs/${id}`),
  createRepair: (payload: {
    device_id?: string;
    mcid?: string;
    mac_address?: string;
    factory_id: string;
    line_id: string;
    update_device_location?: boolean;
    repair_date: string;
    problem_category: ProblemCategory;
    problem: string;
    repair_action: string;
    component_replaced?: string | null;
    status: ActiveRepairStatus;
  }) => request<Repair>("/repairs", { method: "POST", body: JSON.stringify(payload) }),
  updateRepair: (
    id: string,
    payload: {
      factory_id?: string;
      line_id?: string;
      repair_date?: string;
      problem_category?: ProblemCategory;
      problem?: string;
      repair_action?: string;
      component_replaced?: string | null;
      status?: ActiveRepairStatus;
    }
  ) => request<Repair>(`/repairs/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  cancelRepair: (id: string, reason: string) =>
    request<Repair>(`/repairs/${id}/cancel`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  // Photos
  uploadRepairPhoto: (repairId: string, photoType: PhotoType, file: File) => {
    const formData = new FormData();
    formData.append("photo_type", photoType);
    formData.append("file", file);
    return request<RepairPhoto>(`/repairs/${repairId}/photos`, {
      method: "POST",
      body: formData,
    });
  },
  fetchPhotoBlob: async (downloadUrl: string): Promise<string> => {
    const token = getStoredToken();
    const res = await fetch(downloadUrl, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
    if (!res.ok) {
      throw new ApiError("Failed to load repair photo.", res.status);
    }
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },

  // Reports & Exports
  getReportRepairs: (params: RepairFilterParams = {}) =>
    request<Repair[]>(`/reports/repairs${buildQuery(params)}`),
  downloadExport: async (format: "xlsx" | "csv", params: RepairFilterParams = {}) => {
    const token = getStoredToken();
    const query = buildQuery({ ...params, format });
    const res = await fetch(`${API_BASE}/reports/export${query}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError("Export failed.", res.status);
    }
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `iot_repairs.${format}`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  // Users (Admin)
  listUsers: () => request<User[]>("/users"),
  createUser: (payload: {
    username: string;
    full_name?: string | null;
    password: string;
    role: UserRole;
    is_active?: boolean;
  }) => request<User>("/users", { method: "POST", body: JSON.stringify(payload) }),
  updateUser: (
    id: string,
    payload: {
      full_name?: string | null;
      role?: UserRole;
      is_active?: boolean;
      password?: string;
    }
  ) => request<User>(`/users/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  // Settings & Activity Logs
  getSettings: () => request<SystemSettings>("/settings"),
  updateSettings: (payload: Partial<SystemSettings>) =>
    request<SystemSettings>("/settings", { method: "PATCH", body: JSON.stringify(payload) }),
  listActivityLogs: (params: { action?: string; limit?: number } = {}) =>
    request<ActivityLog[]>(`/activity-logs${buildQuery(params)}`),

  // Homelab Repair Tickets (iot_repair_tickets)
  listTickets: (params: {
    status?: string;
    severity?: string;
    source_group?: string;
    device_serial?: string;
    search?: string;
  } = {}) => request<RepairTicket[]>(`/tickets${buildQuery(params)}`),
  getTicket: (id: number | string) => request<RepairTicket>(`/tickets/${id}`),
  createTicket: (payload: {
    device_serial: string;
    source_group?: TicketSourceGroup;
    source_rule?: string;
    severity?: TicketSeverity;
    title: string;
    description?: string;
    assigned_to?: string;
  }) => request<RepairTicket>("/tickets", { method: "POST", body: JSON.stringify(payload) }),
  updateTicket: (
    id: number | string,
    payload: {
      severity?: TicketSeverity;
      status?: TicketStatus;
      title?: string;
      description?: string;
      diagnosis?: string;
      resolution?: string;
      assigned_to?: string;
    }
  ) => request<RepairTicket>(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  addTicketLog: (
    id: number | string,
    payload: { action_type: TicketActionType; message: string }
  ) => request<TicketLog>(`/tickets/${id}/logs`, { method: "POST", body: JSON.stringify(payload) }),
  uploadTicketEvidence: (id: number | string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<RepairTicket>(`/tickets/${id}/evidence`, { method: "POST", body: formData });
  },

  // Preventive Maintenance (iot_device_maintenance)
  listMaintenance: (params: { device_serial?: string; status?: string } = {}) =>
    request<DeviceMaintenance[]>(`/maintenance${buildQuery(params)}`),
  createMaintenance: (payload: {
    device_serial: string;
    task_name: string;
    interval_days: number;
    next_due_at: string;
    assigned_to?: string;
    notes?: string;
  }) =>
    request<DeviceMaintenance>("/maintenance", { method: "POST", body: JSON.stringify(payload) }),
  updateMaintenance: (
    id: number,
    payload: {
      task_name?: string;
      interval_days?: number;
      next_due_at?: string;
      assigned_to?: string;
      status?: MaintenanceStatus;
      notes?: string;
    }
  ) =>
    request<DeviceMaintenance>(`/maintenance/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  completeMaintenance: (id: number, notes = "") =>
    request<DeviceMaintenance>(`/maintenance/${id}/complete`, {
      method: "POST",
      body: JSON.stringify({ notes }),
    }),

  // Aaron Core v3.5 Hub
  getAaronStatus: () => request<AaronStatus>("/aaron/status"),
  getAaronLiveDevices: () => request<AaronLiveDevices>("/aaron/devices/live"),
  getAaronMqttLogs: (params: { group?: string; device?: string; limit?: number } = {}) =>
    request<unknown>(`/aaron/mqtt/logs${buildQuery(params)}`),
  getAaronMqttLive: (params: { group?: string; limit?: number } = {}) =>
    request<unknown>(`/aaron/mqtt/live${buildQuery(params)}`),
  testAaronMqtt: (payload: { device_serial: string; event: string; message: string }) =>
    request<Record<string, unknown>>("/aaron/mqtt/test", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  triggerAaronBackup: () =>
    request<AaronBackupResult>("/aaron/backup", { method: "POST" }),

  // Daily Repair Plans (iot_repair_plans)
  listPlans: (params: { plan_date?: string; status?: string } = {}) =>
    request<RepairPlanItem[]>(`/plans${buildQuery(params)}`),
  createPlanItem: (payload: {
    plan_date?: string;
    device_serial: string;
    device_id?: string | null;
    ticket_id?: number | null;
    priority?: PlanPriority;
    assigned_to?: string;
    notes?: string;
  }) =>
    request<RepairPlanItem>("/plans", { method: "POST", body: JSON.stringify(payload) }),
  updatePlanItem: (
    id: number,
    payload: {
      priority?: PlanPriority;
      status?: PlanStatus;
      assigned_to?: string;
      notes?: string;
    }
  ) =>
    request<RepairPlanItem>(`/plans/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deletePlanItem: (id: number) =>
    request<void>(`/plans/${id}`, { method: "DELETE" }),
};
