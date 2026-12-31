"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Bot, Radio, Upload } from "lucide-react";
import { api } from "@/lib/api";
import { TICKET_SEVERITY_STYLES, TICKET_STATUSES } from "@/lib/constants";
import type { RepairTicket, TicketActionType, TicketStatus } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";
import { StatusBadge } from "@/components/common/StatusBadge";

export default function TicketDetailPage() {
  const params = useParams<{ id: string }>();
  const [ticket, setTicket] = useState<RepairTicket | null>(null);
  const [status, setStatus] = useState<TicketStatus>("open");
  const [diagnosis, setDiagnosis] = useState("");
  const [resolution, setResolution] = useState("");
  const [assignedTo, setAssignedTo] = useState("");

  const [noteType, setNoteType] = useState<TicketActionType>("note");
  const [noteMsg, setNoteMsg] = useState("");
  const [mqttLogs, setMqttLogs] = useState<unknown>(null);
  const [mqttError, setMqttError] = useState<string | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const loadTicket = useCallback(() => {
    if (!params.id) return;
    api
      .getTicket(params.id)
      .then((data) => {
        setTicket(data);
        setStatus(data.status);
        setDiagnosis(data.diagnosis);
        setResolution(data.resolution);
        setAssignedTo(data.assigned_to);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Ticket not found."));
  }, [params.id]);

  useEffect(() => {
    loadTicket();
  }, [loadTicket]);

  const loadDiagnosticMqtt = () => {
    if (!ticket) return;
    setMqttError(null);
    api
      .getAaronMqttLogs({
        group: ticket.source_group === "manual" ? undefined : ticket.source_group,
        device: ticket.device_serial,
        limit: 20,
      })
      .then(setMqttLogs)
      .catch((err) =>
        setMqttError(err instanceof Error ? err.message : "Aaron Core MQTT logs unavailable.")
      );
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticket) return;
    setError(null);
    setSavedMsg(null);
    try {
      const updated = await api.updateTicket(ticket.id, {
        status,
        diagnosis,
        resolution,
        assigned_to: assignedTo,
      });
      setTicket(updated);
      setSavedMsg("Ticket updated (status event synced to Aaron MQTT Hub if online).");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update ticket.");
    }
  };

  const handleAddLog = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticket || !noteMsg.trim()) return;
    setError(null);
    try {
      await api.addTicketLog(ticket.id, { action_type: noteType, message: noteMsg.trim() });
      setNoteMsg("");
      loadTicket();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add log entry.");
    }
  };

  const handleEvidenceUpload = async (file: File | null) => {
    if (!ticket || !file) return;
    setUploading(true);
    setError(null);
    try {
      const updated = await api.uploadTicketEvidence(ticket.id, file);
      setTicket(updated);
      setSavedMsg("Evidence uploaded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evidence upload failed.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell
      title={ticket ? `Ticket ${ticket.ticket_code}` : "Ticket Details"}
      subtitle={ticket ? `${ticket.device_serial} · ${ticket.title}` : "Loading..."}
      actions={
        <Link
          href="/tickets"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Tickets
        </Link>
      }
    >
      <div className="mx-auto max-w-4xl space-y-6">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {savedMsg && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
            {savedMsg}
          </div>
        )}

        {ticket && (
          <>
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={ticket.status} />
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${
                      TICKET_SEVERITY_STYLES[ticket.severity] ?? ""
                    }`}
                  >
                    {ticket.severity}
                  </span>
                  {ticket.source_rule && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                      <Bot className="h-3.5 w-3.5" />
                      {ticket.source_rule}
                    </span>
                  )}
                </div>
                <span className="text-xs text-slate-500">
                  Reported by <strong>{ticket.reported_by}</strong>
                </span>
              </div>

              {ticket.description && (
                <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                  {ticket.description}
                </p>
              )}

              <form onSubmit={handleSave} className="space-y-4 border-t border-slate-100 pt-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-slate-700">Status</label>
                    <select
                      value={status}
                      onChange={(e) => setStatus(e.target.value as TicketStatus)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                    >
                      {TICKET_STATUSES.map((s) => (
                        <option key={s.value} value={s.value}>
                          {s.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-slate-700">
                      Assigned Technician
                    </label>
                    <input
                      type="text"
                      value={assignedTo}
                      onChange={(e) => setAssignedTo(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">Diagnosis</label>
                  <textarea
                    rows={2}
                    value={diagnosis}
                    onChange={(e) => setDiagnosis(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">Resolution</label>
                  <textarea
                    rows={2}
                    value={resolution}
                    onChange={(e) => setResolution(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div className="flex items-center justify-between">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50">
                    <Upload className="h-3.5 w-3.5" />
                    {uploading ? "Uploading..." : "Upload Evidence (MinIO)"}
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="sr-only"
                      disabled={uploading}
                      onChange={(e) => {
                        handleEvidenceUpload(e.target.files?.[0] ?? null);
                        e.target.value = "";
                      }}
                    />
                  </label>
                  <button
                    type="submit"
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700"
                  >
                    Save Changes
                  </button>
                </div>
              </form>

              {ticket.evidence_urls.length > 0 && (
                <div className="border-t border-slate-100 pt-4">
                  <p className="mb-2 text-xs font-semibold text-slate-700">
                    Evidence Attachments ({ticket.evidence_urls.length})
                  </p>
                  <div className="space-y-1.5 text-xs">
                    {ticket.evidence_urls.map((ev, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2"
                      >
                        <span className="truncate font-medium text-slate-800">{ev.filename}</span>
                        <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] uppercase text-slate-600">
                          {ev.storage_backend || "local"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Technician Timeline */}
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
              <h2 className="text-sm font-semibold text-slate-900">
                Technician Activity Log ({ticket.logs.length})
              </h2>
              <form onSubmit={handleAddLog} className="flex flex-col gap-2 sm:flex-row">
                <select
                  value={noteType}
                  onChange={(e) => setNoteType(e.target.value as TicketActionType)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
                >
                  <option value="note">Note</option>
                  <option value="part_replaced">Part Replaced</option>
                </select>
                <input
                  type="text"
                  required
                  value={noteMsg}
                  onChange={(e) => setNoteMsg(e.target.value)}
                  placeholder="Add troubleshooting note or replaced part..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-slate-800 px-4 py-2 text-xs font-medium text-white hover:bg-slate-900"
                >
                  Add Log
                </button>
              </form>

              <div className="space-y-2">
                {ticket.logs.map((l) => (
                  <div
                    key={l.id}
                    className="rounded-lg border border-slate-100 bg-slate-50 px-4 py-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between text-slate-500">
                      <span>
                        <strong className="text-slate-800">{l.actor}</strong> ·{" "}
                        <span className="uppercase">{l.action_type}</span>
                      </span>
                      <span>{new Date(l.created_at).toLocaleString()}</span>
                    </div>
                    <p className="mt-1 text-slate-800">{l.message}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Diagnostic MQTT Logs via Aaron Core */}
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <Radio className="h-4 w-4 text-blue-600" />
                  Diagnostic MQTT Logs (Aaron Core)
                </h2>
                <button
                  type="button"
                  onClick={loadDiagnosticMqtt}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Load Logs for {ticket.device_serial}
                </button>
              </div>
              {mqttError && <p className="text-xs text-amber-700">{mqttError}</p>}
              {mqttLogs !== null && (
                <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                  {JSON.stringify(mqttLogs, null, 2)}
                </pre>
              )}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
