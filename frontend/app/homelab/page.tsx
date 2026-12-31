"use client";

import { useEffect, useState } from "react";
import { Activity, DatabaseBackup, Radio, RefreshCw, Send } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { AaronLiveDevices, AaronStatus } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";

export default function HomelabPage() {
  const { isAdmin } = useAuth();
  const [status, setStatus] = useState<AaronStatus | null>(null);
  const [liveDevices, setLiveDevices] = useState<AaronLiveDevices | null>(null);
  const [mqttLive, setMqttLive] = useState<unknown>(null);
  const [mqttError, setMqttError] = useState<string | null>(null);

  const [testSerial, setTestSerial] = useState("ETL-ESP32-001");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadAll = () => {
    setError(null);
    setMqttError(null);
    api.getAaronStatus().then(setStatus).catch(() => {});
    api.getAaronLiveDevices().then(setLiveDevices).catch(() => {});
    api
      .getAaronMqttLive({ group: "aaron", limit: 20 })
      .then(setMqttLive)
      .catch((err) => {
        setMqttLive(null);
        setMqttError(
          err instanceof Error ? err.message : "Failed to load MQTT live events from Aaron Core."
        );
      });
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleTestMqtt = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await api.testAaronMqtt({
        device_serial: testSerial.trim() || "ETL-ESP32-001",
        event: "integration_check",
        message: "Health check event from perbaikan-iot UI",
      });
      setMessage(`Ingested MQTT test event to topic: ${String(res.topic)}`);
      loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "MQTT test failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleBackup = async () => {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await api.triggerAaronBackup();
      setMessage(
        `Streaming PostgreSQL backup triggered for '${res.database_name}' via Aaron Core v3.5.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backup trigger failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell
      title="Homelab & Aaron Core v3.5 Hub"
      subtitle="Server pulse, live Eternal / PT Industrial telemetry, MQTT Hub, and MinIO backups"
      actions={
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          {isAdmin && (
            <button
              type="button"
              disabled={busy || !status?.configured}
              onClick={handleBackup}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              <DatabaseBackup className="h-3.5 w-3.5" />
              Backup DB to MinIO
            </button>
          )}
        </div>
      }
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

        {/* Aaron Core Connection & Server Pulse */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <Activity className="h-4 w-4 text-blue-600" />
              Aaron Core Connection &amp; Server Pulse
            </h2>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                status?.reachable
                  ? "bg-emerald-100 text-emerald-800"
                  : status?.configured
                    ? "bg-amber-100 text-amber-800"
                    : "bg-slate-200 text-slate-700"
              }`}
            >
              {status?.reachable
                ? "Connected"
                : status?.configured
                  ? "Unreachable"
                  : "Not Configured"}
            </span>
          </div>

          {status && (
            <div className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Aaron Core URL</p>
                <p className="mt-1 font-mono font-semibold text-slate-900">{status.base_url}</p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">MQTT Prefix</p>
                <p className="mt-1 font-mono font-semibold text-slate-900">
                  {status.mqtt_prefix}/#
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Photo Storage Mode</p>
                <p className="mt-1 font-semibold text-slate-900">
                  {status.photo_storage_mode} (bucket: {status.minio_bucket})
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Webhook Secret</p>
                <p className="mt-1 font-semibold text-slate-900">
                  {status.webhook_secret_enabled ? "Enabled (X-Webhook-Secret)" : "Not set"}
                </p>
              </div>
            </div>
          )}

          {status?.error && <p className="text-xs text-amber-700">{status.error}</p>}

          {status?.server_pulse && (
            <pre className="max-h-56 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
              {JSON.stringify(status.server_pulse, null, 2)}
            </pre>
          )}
        </div>

        {/* MQTT Integration Check */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Radio className="h-4 w-4 text-blue-600" />
            MQTT Hub Integration Check
          </h2>
          <form onSubmit={handleTestMqtt} className="flex flex-col gap-2 sm:flex-row">
            <input
              type="text"
              value={testSerial}
              onChange={(e) => setTestSerial(e.target.value)}
              placeholder="Device Serial (e.g. ETL-ESP32-001)"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={busy || !status?.configured}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Send Test Event
            </button>
          </form>
          {mqttError && (
            <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
              {mqttError}
            </p>
          )}
          {mqttLive !== null && (
            <pre className="max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
              {JSON.stringify(mqttLive, null, 2)}
            </pre>
          )}
        </div>

        {/* Live Telemetry Summaries */}
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
            <h2 className="text-sm font-semibold text-slate-900">Eternal ESP32 Summary</h2>
            <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
              {JSON.stringify(liveDevices?.eternal ?? { info: "Unavailable" }, null, 2)}
            </pre>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
            <h2 className="text-sm font-semibold text-slate-900">PT Industrial Summary</h2>
            <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
              {JSON.stringify(liveDevices?.pt_industrial ?? { info: "Unavailable" }, null, 2)}
            </pre>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
