"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { ActivityLog, SystemSettings } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";

export default function SettingsPage() {
  const { refreshSettings } = useAuth();
  const [cfg, setCfg] = useState<SystemSettings | null>(null);
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    Promise.all([api.getSettings(), api.listActivityLogs({ limit: 50 })])
      .then(([s, l]) => {
        setCfg(s);
        setLogs(l);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load settings."));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleToggle = async (key: keyof SystemSettings, value: boolean) => {
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await api.updateSettings({ [key]: value });
      setCfg(updated);
      await refreshSettings();
      setMessage("Policy updated and logged.");
      const updatedLogs = await api.listActivityLogs({ limit: 50 });
      setLogs(updatedLogs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save setting.");
    } finally {
      setSaving(false);
    }
  };

  const policies: { key: keyof SystemSettings; title: string; description: string }[] = [
    {
      key: "allow_technician_device_registration",
      title: "Allow technicians to register new devices",
      description:
        "When enabled, technicians can register an unknown MCID/MAC directly during repair intake.",
    },
    {
      key: "require_photo_before",
      title: "Require before-repair photo on new repairs",
      description:
        "When enabled, technicians must attach a before-repair photo in the repair form.",
    },
    {
      key: "allow_technician_edit_any_repair",
      title: "Allow technicians to edit any repair record",
      description:
        "When disabled, technicians can only edit repairs they created themselves.",
    },
  ];

  return (
    <AppShell
      title="Settings & Audit Log"
      subtitle="Configure role policies and inspect system activity logs (Admin only)"
      adminOnly
    >
      <div className="space-y-6">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {message && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
            {message}
          </div>
        )}

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <ShieldCheck className="h-4 w-4 text-blue-600" />
            Policy Settings
          </h2>

          {cfg ? (
            <div className="divide-y divide-slate-100">
              {policies.map((p) => (
                <div key={p.key} className="flex items-center justify-between gap-4 py-4">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{p.title}</p>
                    <p className="text-xs text-slate-500">{p.description}</p>
                  </div>
                  <label className="relative inline-flex cursor-pointer items-center">
                    <input
                      type="checkbox"
                      checked={cfg[p.key]}
                      disabled={saving}
                      onChange={(e) => handleToggle(p.key, e.target.checked)}
                      className="h-5 w-5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                    />
                  </label>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">Loading settings...</p>
          )}
        </div>

        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-6 py-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent Activity Audit Log</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-100 bg-slate-50 font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Timestamp</th>
                  <th className="px-5 py-3">User</th>
                  <th className="px-5 py-3">Action</th>
                  <th className="px-5 py-3">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-5 py-8 text-center text-slate-500">
                      No audit events logged yet.
                    </td>
                  </tr>
                ) : (
                  logs.map((entry) => (
                    <tr key={entry.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 whitespace-nowrap text-slate-500">
                        {new Date(entry.created_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 font-mono font-medium text-slate-700">
                        {entry.username || "system"}
                      </td>
                      <td className="px-5 py-3">
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                          {entry.action}
                        </span>
                      </td>
                      <td className="px-5 py-3 text-slate-700">{entry.description}</td>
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
