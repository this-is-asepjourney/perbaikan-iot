"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  CalendarCheck,
  CheckCircle2,
  Clock,
  Cpu,
  QrCode,
  RefreshCw,
  TrendingDown,
  TrendingUp,
  Wrench,
} from "lucide-react";
import { api } from "@/lib/api";
import { PROBLEM_CATEGORY_LABELS } from "@/lib/constants";
import type { DailyTrendPoint, DashboardSummary, RepairPlanItem } from "@/lib/types";
import { StatusBadge } from "@/components/common/StatusBadge";

function formatShortDate(isoDate: string): string {
  const parts = isoDate.split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}`;
}

export function DashboardView() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [todayPlans, setTodayPlans] = useState<RepairPlanItem[]>([]);
  const [rangeDays, setRangeDays] = useState<7 | 14>(14);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [lastUpdated, setLastUpdated] = useState<string>("");
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const [sum, plans] = await Promise.all([
        api.getDashboardSummary(),
        api.listPlans().catch(() => [] as RepairPlanItem[]),
      ]);
      setSummary(sum);
      setTodayPlans(plans);
      setError(null);
      setLastUpdated(
        new Date().toLocaleTimeString("id-ID", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        })
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (!autoRefresh) return;
    const timer = window.setInterval(() => {
      loadDashboard();
    }, 30000);
    return () => window.clearInterval(timer);
  }, [autoRefresh, loadDashboard]);

  const trends: DailyTrendPoint[] = useMemo(() => {
    const all = summary?.daily_trends ?? [];
    if (all.length <= rangeDays) return all;
    return all.slice(all.length - rangeDays);
  }, [summary?.daily_trends, rangeDays]);

  const trendTotals = useMemo(() => {
    const incoming = trends.reduce((acc, t) => acc + t.incoming_repairs, 0);
    const completed = trends.reduce((acc, t) => acc + t.completed_repairs, 0);
    return {
      incoming,
      completed,
      net: incoming - completed,
    };
  }, [trends]);

  if (error && !summary) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  if (loading || !summary) {
    return (
      <div className="space-y-4 py-8">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <div
              key={n}
              className="h-28 animate-pulse rounded-xl border border-slate-200 bg-white p-5"
            />
          ))}
        </div>
        <div className="h-72 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  const activeBacklog = summary.pending_repairs + summary.in_progress_repairs;
  const completionRate =
    summary.total_repairs > 0
      ? Math.round((summary.completed_repairs / summary.total_repairs) * 100)
      : 0;

  const maxFactory = Math.max(1, ...summary.repairs_by_factory.map((f) => f.repair_count));
  const maxLine = Math.max(1, ...summary.repairs_by_line.map((l) => l.repair_count));
  const maxTrendVal = Math.max(
    1,
    ...trends.map((t) => Math.max(t.incoming_repairs, t.completed_repairs))
  );
  const maxNetAbs = Math.max(1, ...trends.map((t) => Math.abs(t.net_change)));

  const planDone = todayPlans.filter((p) => p.status === "done").length;

  const statusSegments = [
    { label: "Completed", value: summary.completed_repairs, color: "bg-emerald-500", dot: "bg-emerald-500" },
    { label: "In Progress", value: summary.in_progress_repairs, color: "bg-blue-500", dot: "bg-blue-500" },
    { label: "Pending", value: summary.pending_repairs, color: "bg-amber-400", dot: "bg-amber-400" },
    { label: "Failed", value: summary.failed_repairs, color: "bg-rose-500", dot: "bg-rose-500" },
    {
      label: "Need Replacement",
      value: summary.need_replacement_repairs,
      color: "bg-purple-500",
      dot: "bg-purple-500",
    },
  ];
  const statusTotal = Math.max(
    1,
    statusSegments.reduce((sum, seg) => sum + seg.value, 0)
  );

  // SVG chart dimensions
  const chartW = 760;
  const chartH = 220;
  const padL = 34;
  const padR = 14;
  const padT = 16;
  const padB = 28;
  const innerW = chartW - padL - padR;
  const innerH = chartH - padT - padB;
  const slotW = trends.length > 0 ? innerW / trends.length : innerW;
  const barW = Math.min(18, Math.max(6, slotW * 0.28));

  const hoveredPoint = hoveredIdx !== null ? trends[hoveredIdx] ?? null : null;

  return (
    <div className="space-y-6">
      {/* NOC Operations Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700">
            <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-500" />
            Live Monitoring
          </span>
          {lastUpdated && (
            <span className="text-slate-500">
              Update terakhir: <span className="font-mono text-slate-700">{lastUpdated}</span>
            </span>
          )}
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-slate-600">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600"
            />
            Auto-refresh 30s
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/plan"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <CalendarCheck className="h-3.5 w-3.5 text-blue-600" />
            Daily Plan ({planDone}/{todayPlans.length})
          </Link>
          <Link
            href="/tickets"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Activity className="h-3.5 w-3.5 text-amber-600" />
            Auto-Tickets
          </Link>
          <button
            type="button"
            onClick={loadDashboard}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <Link
            href="/repairs/new"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm hover:bg-blue-700"
          >
            <QrCode className="h-3.5 w-3.5" />
            New Repair
          </Link>
        </div>
      </div>

      {/* Executive KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Fleet Devices
            </p>
            <span className="rounded-lg bg-blue-50 p-2 text-blue-600">
              <Cpu className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
            {summary.total_devices}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            Total perangkat IoT terdaftar di semua line
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Active Backlog
            </p>
            <span className="rounded-lg bg-amber-50 p-2 text-amber-600">
              <Clock className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <p className="text-3xl font-bold tracking-tight text-slate-900">{activeBacklog}</p>
            <span className="text-xs font-medium text-slate-500">
              ({summary.pending_repairs} pending · {summary.in_progress_repairs} proses)
            </span>
          </div>
          <p className="mt-1.5 text-xs text-slate-500">
            {summary.failed_repairs + summary.need_replacement_repairs} butuh penggantian / gagal
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Completion Rate
            </p>
            <span className="rounded-lg bg-emerald-50 p-2 text-emerald-600">
              <CheckCircle2 className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <p className="text-3xl font-bold tracking-tight text-slate-900">{completionRate}%</p>
            <span className="text-xs font-medium text-emerald-700">
              {summary.completed_repairs} / {summary.total_repairs} selesai
            </span>
          </div>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-emerald-500 transition-all"
              style={{ width: `${completionRate}%` }}
            />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Net Flow ({rangeDays} Hari)
            </p>
            <span
              className={`rounded-lg p-2 ${
                trendTotals.net <= 0
                  ? "bg-emerald-50 text-emerald-600"
                  : "bg-rose-50 text-rose-600"
              }`}
            >
              {trendTotals.net <= 0 ? (
                <TrendingDown className="h-4 w-4" />
              ) : (
                <TrendingUp className="h-4 w-4" />
              )}
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <p
              className={`text-3xl font-bold tracking-tight ${
                trendTotals.net <= 0 ? "text-emerald-600" : "text-rose-600"
              }`}
            >
              {trendTotals.net > 0 ? `+${trendTotals.net}` : trendTotals.net}
            </p>
            <span className="text-xs font-medium text-slate-500">
              {trendTotals.net <= 0 ? "Backlog berkurang" : "Backlog bertambah"}
            </span>
          </div>
          <div className="mt-1.5 flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-0.5 font-medium text-blue-600">
              <ArrowUpRight className="h-3.5 w-3.5" />
              {trendTotals.incoming} masuk
            </span>
            <span className="inline-flex items-center gap-0.5 font-medium text-emerald-600">
              <ArrowDownRight className="h-3.5 w-3.5" />
              {trendTotals.completed} selesai
            </span>
          </div>
        </div>
      </div>

      {/* Main Monitoring Chart: Perkembangan (Masuk) vs Pengurangan (Selesai) */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Grafik Perkembangan &amp; Pengurangan Perbaikan
            </h2>
            <p className="text-xs text-slate-500">
              Perbandingan kasus perbaikan baru masuk vs selesai per hari ({rangeDays} hari terakhir)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-3 text-xs">
              <span className="inline-flex items-center gap-1.5 text-slate-700">
                <span className="h-2.5 w-2.5 rounded-sm bg-blue-500" />
                Masuk (Perkembangan)
              </span>
              <span className="inline-flex items-center gap-1.5 text-slate-700">
                <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" />
                Selesai (Pengurangan)
              </span>
            </div>
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-medium">
              <button
                type="button"
                onClick={() => setRangeDays(7)}
                className={`rounded-md px-2.5 py-1 transition ${
                  rangeDays === 7 ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"
                }`}
              >
                7 Hari
              </button>
              <button
                type="button"
                onClick={() => setRangeDays(14)}
                className={`rounded-md px-2.5 py-1 transition ${
                  rangeDays === 14 ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"
                }`}
              >
                14 Hari
              </button>
            </div>
          </div>
        </div>

        {/* Hover Summary Strip */}
        <div className="mb-2 flex min-h-6 items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 text-xs">
          {hoveredPoint ? (
            <div className="flex flex-wrap items-center gap-4">
              <span className="font-mono font-semibold text-slate-800">{hoveredPoint.date}</span>
              <span className="text-blue-700">
                Masuk: <strong>{hoveredPoint.incoming_repairs}</strong>
              </span>
              <span className="text-emerald-700">
                Selesai: <strong>{hoveredPoint.completed_repairs}</strong>
              </span>
              <span
                className={
                  hoveredPoint.net_change <= 0 ? "text-emerald-700" : "text-rose-700"
                }
              >
                Net:{" "}
                <strong>
                  {hoveredPoint.net_change > 0
                    ? `+${hoveredPoint.net_change}`
                    : hoveredPoint.net_change}
                </strong>
              </span>
            </div>
          ) : (
            <span className="text-slate-500">
              Arahkan kursor ke batang grafik untuk melihat detail harian.
            </span>
          )}
        </div>

        {/* Dual-Bar SVG Chart */}
        <div className="w-full overflow-x-auto">
          <svg
            viewBox={`0 0 ${chartW} ${chartH}`}
            className="h-56 w-full min-w-[540px]"
            role="img"
            aria-label="Grafik perkembangan dan pengurangan perbaikan harian"
          >
            {/* Horizontal grid lines */}
            {[0, 0.25, 0.5, 0.75, 1].map((ratio) => {
              const y = padT + innerH * (1 - ratio);
              const tickVal = Math.round(maxTrendVal * ratio);
              return (
                <g key={ratio}>
                  <line
                    x1={padL}
                    x2={chartW - padR}
                    y1={y}
                    y2={y}
                    stroke="#e2e8f0"
                    strokeDasharray={ratio === 0 ? undefined : "3 3"}
                  />
                  <text
                    x={padL - 6}
                    y={y + 3}
                    textAnchor="end"
                    fontSize="10"
                    fill="#64748b"
                  >
                    {tickVal}
                  </text>
                </g>
              );
            })}

            {/* Bars per day */}
            {trends.map((pt, idx) => {
              const cx = padL + idx * slotW + slotW / 2;
              const incH = (pt.incoming_repairs / maxTrendVal) * innerH;
              const compH = (pt.completed_repairs / maxTrendVal) * innerH;
              const isHovered = hoveredIdx === idx;
              return (
                <g
                  key={pt.date}
                  onMouseEnter={() => setHoveredIdx(idx)}
                  onMouseLeave={() => setHoveredIdx(null)}
                  className="cursor-pointer"
                >
                  {isHovered && (
                    <rect
                      x={padL + idx * slotW + 2}
                      y={padT}
                      width={slotW - 4}
                      height={innerH}
                      rx={4}
                      fill="#f1f5f9"
                    />
                  )}
                  {/* Incoming bar */}
                  <rect
                    x={cx - barW - 1.5}
                    y={padT + innerH - incH}
                    width={barW}
                    height={Math.max(incH, pt.incoming_repairs > 0 ? 3 : 0)}
                    rx={3}
                    fill={isHovered ? "#2563eb" : "#3b82f6"}
                  />
                  {/* Completed bar */}
                  <rect
                    x={cx + 1.5}
                    y={padT + innerH - compH}
                    width={barW}
                    height={Math.max(compH, pt.completed_repairs > 0 ? 3 : 0)}
                    rx={3}
                    fill={isHovered ? "#059669" : "#10b981"}
                  />
                  {/* Date label */}
                  <text
                    x={cx}
                    y={chartH - 8}
                    textAnchor="middle"
                    fontSize="10"
                    fill={isHovered ? "#0f172a" : "#64748b"}
                    fontWeight={isHovered ? "600" : "400"}
                  >
                    {formatShortDate(pt.date)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Net Change Strip (Pertambahan vs Pengurangan) */}
        <div className="mt-4 border-t border-slate-100 pt-3">
          <div className="mb-2 flex items-center justify-between text-[11px] text-slate-500">
            <span className="font-medium text-slate-700">
              Net Delta Harian (Positif = Backlog Bertambah, Negatif = Berkurang)
            </span>
            <span>Skala ±{maxNetAbs}</span>
          </div>
          <div className="grid gap-1.5" style={{ gridTemplateColumns: `repeat(${trends.length || 1}, minmax(0, 1fr))` }}>
            {trends.map((pt) => {
              const tone =
                pt.net_change === 0
                  ? "bg-slate-100 text-slate-500"
                  : pt.net_change < 0
                    ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                    : "bg-rose-50 text-rose-700 border border-rose-200";
              return (
                <div
                  key={pt.date}
                  title={`${pt.date}: Masuk ${pt.incoming_repairs}, Selesai ${pt.completed_repairs}`}
                  className={`rounded-md py-1 text-center font-mono text-[11px] font-semibold ${tone}`}
                >
                  {pt.net_change > 0 ? `+${pt.net_change}` : pt.net_change}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Status Breakdown + Today's Plan */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Distribusi Status Perbaikan</h2>
            <span className="text-xs text-slate-500">Total {summary.total_repairs} record</span>
          </div>
          <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-slate-100">
            {statusSegments.map((seg) =>
              seg.value > 0 ? (
                <div
                  key={seg.label}
                  className={`${seg.color} transition-all`}
                  style={{ width: `${(seg.value / statusTotal) * 100}%` }}
                  title={`${seg.label}: ${seg.value}`}
                />
              ) : null
            )}
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {statusSegments.map((seg) => (
              <div
                key={seg.label}
                className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2 text-xs"
              >
                <span className="inline-flex items-center gap-2 text-slate-700">
                  <span className={`h-2.5 w-2.5 rounded-full ${seg.dot}`} />
                  {seg.label}
                </span>
                <span className="font-mono font-semibold text-slate-900">{seg.value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Target Perbaikan Hari Ini</h2>
            <Link href="/plan" className="text-xs font-medium text-blue-600 hover:underline">
              Kelola Plan →
            </Link>
          </div>
          {todayPlans.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-200 p-5 text-center">
              <p className="text-xs text-slate-500">Belum ada device dijadwalkan hari ini.</p>
              <Link
                href="/plan"
                className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
              >
                + Pilih Device Hari Ini
              </Link>
            </div>
          ) : (
            <div className="space-y-2">
              {todayPlans.slice(0, 4).map((p) => (
                <div
                  key={p.id}
                  className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/60 px-3 py-2 text-xs"
                >
                  <div className="min-w-0">
                    <p className="truncate font-mono font-semibold text-slate-900">
                      {p.device_serial}
                    </p>
                    <p className="truncate text-[11px] text-slate-500">
                      {p.notes || p.factory_name || "Tanpa catatan"}
                    </p>
                  </div>
                  <span
                    className={`ml-2 shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      p.status === "done"
                        ? "bg-emerald-100 text-emerald-700"
                        : p.status === "in_progress"
                          ? "bg-amber-100 text-amber-700"
                          : "bg-blue-100 text-blue-700"
                    }`}
                  >
                    {p.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Factory & Line Breakdown */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Repairs by Factory</h2>
          {summary.repairs_by_factory.length === 0 ? (
            <p className="text-xs text-slate-500">No factories registered yet.</p>
          ) : (
            <div className="space-y-3">
              {summary.repairs_by_factory.map((item) => (
                <div key={item.factory_id}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {item.factory_name}{" "}
                      <span className="text-slate-400">({item.factory_code})</span>
                    </span>
                    <span className="font-mono font-semibold text-slate-900">
                      {item.repair_count}
                    </span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-blue-600 transition-all"
                      style={{ width: `${(item.repair_count / maxFactory) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Repairs by Line</h2>
          {summary.repairs_by_line.length === 0 ? (
            <p className="text-xs text-slate-500">No production lines registered yet.</p>
          ) : (
            <div className="space-y-3">
              {summary.repairs_by_line.slice(0, 8).map((item) => (
                <div key={item.line_id}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {item.factory_name} / {item.line_name}
                    </span>
                    <span className="font-mono font-semibold text-slate-900">
                      {item.repair_count}
                    </span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-emerald-600 transition-all"
                      style={{ width: `${(item.repair_count / maxLine) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Recent Repair Activity */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <div className="flex items-center gap-2">
            <Wrench className="h-4 w-4 text-slate-500" />
            <h2 className="text-sm font-semibold text-slate-900">Recent Repair Activity</h2>
          </div>
          <Link href="/repairs" className="text-xs font-medium text-blue-600 hover:underline">
            Lihat Semua →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50 text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-6 py-3">Repair ID</th>
                <th className="px-6 py-3">Device</th>
                <th className="px-6 py-3">Location</th>
                <th className="px-6 py-3">Category</th>
                <th className="px-6 py-3">Date</th>
                <th className="px-6 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.recent_repairs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-xs text-slate-500">
                    No repair records yet. Scan a device to create your first repair.
                  </td>
                </tr>
              ) : (
                summary.recent_repairs.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-mono text-xs font-semibold">
                      <Link href={`/repairs/${r.id}`} className="text-blue-600 hover:underline">
                        {r.repair_code}
                      </Link>
                    </td>
                    <td className="px-6 py-3 text-xs">
                      <Link
                        href={`/devices/${r.device_id}`}
                        className="font-mono font-medium text-slate-900 hover:underline"
                      >
                        {r.mcid || r.mac_address}
                      </Link>
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">
                      {r.factory_name} / {r.line_name}
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">
                      {PROBLEM_CATEGORY_LABELS[r.problem_category] ?? r.problem_category}
                    </td>
                    <td className="px-6 py-3 text-xs text-slate-600">{r.repair_date}</td>
                    <td className="px-6 py-3">
                      <StatusBadge status={r.status} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
