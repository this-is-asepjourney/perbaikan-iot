"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ACTIVE_REPAIR_STATUSES, PROBLEM_CATEGORIES } from "@/lib/constants";
import type { ActiveRepairStatus, Factory, Line, ProblemCategory, Repair } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";

export default function EditRepairPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();

  const [repair, setRepair] = useState<Repair | null>(null);
  const [factories, setFactories] = useState<Factory[]>([]);
  const [lines, setLines] = useState<Line[]>([]);

  const [factoryId, setFactoryId] = useState("");
  const [lineId, setLineId] = useState("");
  const [repairDate, setRepairDate] = useState("");
  const [problemCategory, setProblemCategory] = useState<ProblemCategory>("hardware_failure");
  const [problem, setProblem] = useState("");
  const [repairAction, setRepairAction] = useState("");
  const [componentReplaced, setComponentReplaced] = useState("");
  const [status, setStatus] = useState<ActiveRepairStatus>("pending");
  const [confirmCompleted, setConfirmCompleted] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.listFactories().then(setFactories).catch(() => {});
  }, []);

  useEffect(() => {
    if (!params.id) return;
    api
      .getRepair(params.id)
      .then((data) => {
        setRepair(data);
        setFactoryId(data.factory_id);
        setLineId(data.line_id);
        setRepairDate(data.repair_date);
        setProblemCategory(data.problem_category);
        setProblem(data.problem);
        setRepairAction(data.repair_action);
        setComponentReplaced(data.component_replaced ?? "");
        if (data.status !== "cancelled") {
          setStatus(data.status);
          if (data.status === "completed") {
            setConfirmCompleted(true);
          }
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load repair record."));
  }, [params.id]);

  useEffect(() => {
    if (!factoryId) return;
    api
      .listLines(factoryId)
      .then((data) => {
        setLines(data);
        setLineId((prev) => (prev && data.some((l) => l.id === prev) ? prev : data[0]?.id ?? ""));
      })
      .catch(() => {});
  }, [factoryId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!repair) return;
    setError(null);
    if (status === "completed") {
      if (!repairAction.trim()) {
        setError("Repair action is required before marking as Completed.");
        return;
      }
      if (!confirmCompleted) {
        setError("Please confirm the repair result before marking as Completed.");
        return;
      }
    }
    setSubmitting(true);
    try {
      await api.updateRepair(repair.id, {
        factory_id: factoryId,
        line_id: lineId,
        repair_date: repairDate,
        problem_category: problemCategory,
        problem: problem.trim(),
        repair_action: repairAction.trim(),
        component_replaced: componentReplaced.trim() || null,
        status,
      });
      router.push(`/repairs/${repair.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update repair.");
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      title={repair ? `Edit Repair ${repair.repair_code}` : "Edit Repair"}
      subtitle={repair ? `Device: ${repair.mcid || repair.mac_address}` : "Loading..."}
    >
      <div className="mx-auto max-w-3xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        {error && (
          <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {repair?.is_cancelled ? (
          <p className="text-sm text-slate-600">Cancelled repair records cannot be edited.</p>
        ) : repair ? (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Factory *</label>
                <select
                  value={factoryId}
                  onChange={(e) => setFactoryId(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {factories.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.code})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Line *</label>
                <select
                  value={lineId}
                  onChange={(e) => setLineId(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {lines.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.name} ({l.code})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Repair Date *</label>
                <input
                  type="date"
                  value={repairDate}
                  onChange={(e) => setRepairDate(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Problem Category *
                </label>
                <select
                  value={problemCategory}
                  onChange={(e) => setProblemCategory(e.target.value as ProblemCategory)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {PROBLEM_CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Problem Description *
              </label>
              <textarea
                rows={3}
                required
                value={problem}
                onChange={(e) => setProblem(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Repair Action</label>
              <textarea
                rows={3}
                value={repairAction}
                onChange={(e) => setRepairAction(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Component Replaced
                </label>
                <input
                  type="text"
                  value={componentReplaced}
                  onChange={(e) => setComponentReplaced(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Status *</label>
                <select
                  value={status}
                  onChange={(e) => {
                    setStatus(e.target.value as ActiveRepairStatus);
                    if (e.target.value !== "completed") setConfirmCompleted(false);
                  }}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {ACTIVE_REPAIR_STATUSES.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {status === "completed" && (
              <label className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                <input
                  type="checkbox"
                  checked={confirmCompleted}
                  onChange={(e) => setConfirmCompleted(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-emerald-600"
                />
                <span>I confirm the repair result has been verified.</span>
              </label>
            )}

            <div className="flex items-center justify-end gap-3 pt-2">
              <Link
                href={`/repairs/${repair.id}`}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </Link>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? "Saving..." : "Save Changes"}
              </button>
            </div>
          </form>
        ) : (
          <p className="py-8 text-center text-sm text-slate-500">Loading repair record...</p>
        )}
      </div>
    </AppShell>
  );
}
