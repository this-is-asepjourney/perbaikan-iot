"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Plus } from "lucide-react";
import { api } from "@/lib/api";
import type { DeviceMaintenance } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function MaintenancePage() {
  const [items, setItems] = useState<DeviceMaintenance[]>([]);
  const [showAdd, setShowAdd] = useState(false);

  const [deviceSerial, setDeviceSerial] = useState("");
  const [taskName, setTaskName] = useState("");
  const [intervalDays, setIntervalDays] = useState(30);
  const [nextDueDate, setNextDueDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 30);
    return d.toISOString().slice(0, 10);
  });
  const [assignedTo, setAssignedTo] = useState("");
  const [notes, setNotes] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadSchedules = () => {
    api
      .listMaintenance()
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load schedules."));
  };

  useEffect(() => {
    loadSchedules();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await api.createMaintenance({
        device_serial: deviceSerial.trim(),
        task_name: taskName.trim(),
        interval_days: Number(intervalDays),
        next_due_at: new Date(`${nextDueDate}T09:00:00+07:00`).toISOString(),
        assigned_to: assignedTo.trim(),
        notes: notes.trim(),
      });
      setDeviceSerial("");
      setTaskName("");
      setAssignedTo("");
      setNotes("");
      setShowAdd(false);
      setSuccess("Maintenance schedule created.");
      loadSchedules();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create schedule.");
    }
  };

  const handleComplete = async (item: DeviceMaintenance) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await api.completeMaintenance(item.id);
      setSuccess(
        `Completed '${updated.task_name}' for ${updated.device_serial}. Next due: ${new Date(
          updated.next_due_at
        ).toLocaleDateString()}.`
      );
      loadSchedules();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to complete task.");
    }
  };

  return (
    <AppShell
      title="Preventive Maintenance"
      subtitle="Recurring inspection and cleaning schedules (iot_device_maintenance)"
      actions={
        <button
          type="button"
          onClick={() => setShowAdd((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-blue-700"
        >
          <Plus className="h-4 w-4" />
          {showAdd ? "Close Form" : "Add Schedule"}
        </button>
      }
    >
      <div className="space-y-4">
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

        {showAdd && (
          <form
            onSubmit={handleCreate}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
          >
            <h2 className="text-sm font-semibold text-slate-900">New Maintenance Schedule</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                required
                value={deviceSerial}
                onChange={(e) => setDeviceSerial(e.target.value)}
                placeholder="Device Serial (e.g. ETL-ESP32-001)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="text"
                required
                value={taskName}
                onChange={(e) => setTaskName(e.target.value)}
                placeholder="Task name (e.g. Check PSU & enclosure)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="number"
                required
                min={1}
                max={3650}
                value={intervalDays}
                onChange={(e) => setIntervalDays(Number(e.target.value))}
                placeholder="Interval (days)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="date"
                required
                value={nextDueDate}
                onChange={(e) => setNextDueDate(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <input
                type="text"
                value={assignedTo}
                onChange={(e) => setAssignedTo(e.target.value)}
                placeholder="Assigned technician"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Notes (optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-medium text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700"
              >
                Create Schedule
              </button>
            </div>
          </form>
        )}

        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50 text-xs font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Device</th>
                  <th className="px-5 py-3">Task</th>
                  <th className="px-5 py-3">Interval</th>
                  <th className="px-5 py-3">Last Done</th>
                  <th className="px-5 py-3">Next Due</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-5 py-8 text-center text-xs text-slate-500">
                      No preventive maintenance schedules registered yet.
                    </td>
                  </tr>
                ) : (
                  items.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs font-semibold text-slate-900">
                        {item.device_serial}
                      </td>
                      <td className="px-5 py-3 text-xs">
                        <p className="font-medium text-slate-800">{item.task_name}</p>
                        {item.assigned_to && (
                          <p className="text-[11px] text-slate-500">PIC: {item.assigned_to}</p>
                        )}
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-600">{item.interval_days} days</td>
                      <td className="px-5 py-3 text-xs text-slate-500">
                        {item.last_done_at ? new Date(item.last_done_at).toLocaleDateString() : "—"}
                      </td>
                      <td className="px-5 py-3 text-xs font-medium text-slate-800">
                        {new Date(item.next_due_at).toLocaleDateString()}
                      </td>
                      <td className="px-5 py-3">
                        <StatusBadge status={item.effective_status} />
                      </td>
                      <td className="px-5 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleComplete(item)}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Mark Done
                        </button>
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
