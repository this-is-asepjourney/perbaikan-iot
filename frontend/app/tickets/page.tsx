"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Bot, Plus, Search } from "lucide-react";
import { api } from "@/lib/api";
import {
  TICKET_SEVERITIES,
  TICKET_SEVERITY_STYLES,
  TICKET_SOURCE_GROUPS,
  TICKET_STATUSES,
} from "@/lib/constants";
import type {
  RepairTicket,
  TicketSeverity,
  TicketSourceGroup,
} from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function TicketsPage() {
  const [tickets, setTickets] = useState<RepairTicket[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [groupFilter, setGroupFilter] = useState("");
  const [search, setSearch] = useState("");

  const [showCreate, setShowCreate] = useState(false);
  const [deviceSerial, setDeviceSerial] = useState("");
  const [sourceGroup, setSourceGroup] = useState<TicketSourceGroup>("manual");
  const [severity, setSeverity] = useState<TicketSeverity>("medium");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assignedTo, setAssignedTo] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadTickets = () => {
    setLoading(true);
    setError(null);
    api
      .listTickets({
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
        source_group: groupFilter || undefined,
        search: search.trim() || undefined,
      })
      .then(setTickets)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load tickets."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadTickets();
  }, [statusFilter, severityFilter, groupFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createTicket({
        device_serial: deviceSerial.trim(),
        source_group: sourceGroup,
        severity,
        title: title.trim(),
        description: description.trim(),
        assigned_to: assignedTo.trim(),
      });
      setDeviceSerial("");
      setTitle("");
      setDescription("");
      setAssignedTo("");
      setShowCreate(false);
      loadTickets();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create ticket.");
    }
  };

  return (
    <AppShell
      title="Repair Tickets"
      subtitle="Homelab auto-tickets from Aaron Brain (aaron_rules) and manual technician tickets"
      actions={
        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-blue-700"
        >
          <Plus className="h-4 w-4" />
          {showCreate ? "Close Form" : "New Ticket"}
        </button>
      }
    >
      <div className="space-y-4">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {showCreate && (
          <form
            onSubmit={handleCreate}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
          >
            <h2 className="text-sm font-semibold text-slate-900">Create Repair Ticket</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                required
                value={deviceSerial}
                onChange={(e) => setDeviceSerial(e.target.value)}
                placeholder="Device Serial / MCID (e.g. ETL-ESP32-001)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={sourceGroup}
                onChange={(e) => setSourceGroup(e.target.value as TicketSourceGroup)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {TICKET_SOURCE_GROUPS.map((g) => (
                  <option key={g.value} value={g.value}>
                    {g.label}
                  </option>
                ))}
              </select>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value as TicketSeverity)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {TICKET_SEVERITIES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={assignedTo}
                onChange={(e) => setAssignedTo(e.target.value)}
                placeholder="Assigned technician (optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ticket title (e.g. Sensor DHT11 overheat > 35C)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description or observed alert details..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-medium text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700"
              >
                Submit Ticket
              </button>
            </div>
          </form>
        )}

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="grid gap-3 md:grid-cols-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadTickets();
              }}
              className="relative"
            >
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search code, MCID, title..."
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </form>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Statuses</option>
              {TICKET_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Severities</option>
              {TICKET_SEVERITIES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            <select
              value={groupFilter}
              onChange={(e) => setGroupFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Sources</option>
              {TICKET_SOURCE_GROUPS.map((g) => (
                <option key={g.value} value={g.value}>
                  {g.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50 text-xs font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Ticket Code</th>
                  <th className="px-5 py-3">Device</th>
                  <th className="px-5 py-3">Title &amp; Source</th>
                  <th className="px-5 py-3">Severity</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Opened</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                      Loading tickets...
                    </td>
                  </tr>
                ) : tickets.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                      No tickets yet. Create one manually or trigger an Aaron Brain rule webhook.
                    </td>
                  </tr>
                ) : (
                  tickets.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs font-semibold">
                        <Link href={`/tickets/${t.id}`} className="text-blue-600 hover:underline">
                          {t.ticket_code}
                        </Link>
                      </td>
                      <td className="px-5 py-3 font-mono text-xs font-medium text-slate-900">
                        {t.device_serial}
                      </td>
                      <td className="px-5 py-3 text-xs">
                        <p className="font-medium text-slate-900">{t.title}</p>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 uppercase">
                            {t.source_group}
                          </span>
                          {t.source_rule && (
                            <span className="inline-flex items-center gap-1 rounded bg-indigo-50 px-1.5 py-0.5 text-indigo-700">
                              <Bot className="h-3 w-3" />
                              {t.source_rule}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-5 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${
                            TICKET_SEVERITY_STYLES[t.severity] ?? "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {t.severity}
                        </span>
                      </td>
                      <td className="px-5 py-3">
                        <StatusBadge status={t.status} />
                      </td>
                      <td className="px-5 py-3 text-xs text-slate-500 whitespace-nowrap">
                        {new Date(t.opened_at).toLocaleString()}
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
