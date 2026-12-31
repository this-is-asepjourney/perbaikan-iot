"use client";

import { useEffect, useState } from "react";
import { Factory as FactoryIcon, Plus } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Factory, Line } from "@/lib/types";
import { AppShell } from "@/components/common/AppShell";

export default function FactoriesPage() {
  const { isAdmin } = useAuth();
  const [factories, setFactories] = useState<Factory[]>([]);
  const [selectedFactoryId, setSelectedFactoryId] = useState<string>("");
  const [lines, setLines] = useState<Line[]>([]);

  const [newFactoryName, setNewFactoryName] = useState("");
  const [newFactoryCode, setNewFactoryCode] = useState("");
  const [newLineName, setNewLineName] = useState("");
  const [newLineCode, setNewLineCode] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadFactories = () => {
    api
      .listFactories()
      .then((data) => {
        setFactories(data);
        setSelectedFactoryId((prev) => {
          if (prev && data.some((f) => f.id === prev)) return prev;
          return data[0]?.id ?? "";
        });
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load factories."));
  };

  useEffect(() => {
    loadFactories();
  }, []);

  useEffect(() => {
    if (!selectedFactoryId) {
      setLines([]);
      return;
    }
    api
      .listLines(selectedFactoryId)
      .then(setLines)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load lines."));
  }, [selectedFactoryId]);

  const handleCreateFactory = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      const created = await api.createFactory({
        name: newFactoryName.trim(),
        code: newFactoryCode.trim(),
      });
      setNewFactoryName("");
      setNewFactoryCode("");
      setSuccess(`Factory '${created.name}' created.`);
      setSelectedFactoryId(created.id);
      loadFactories();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create factory.");
    }
  };

  const handleCreateLine = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFactoryId) return;
    setError(null);
    setSuccess(null);
    try {
      const created = await api.createLine(selectedFactoryId, {
        name: newLineName.trim(),
        code: newLineCode.trim(),
      });
      setNewLineName("");
      setNewLineCode("");
      setSuccess(`Line '${created.name}' added.`);
      const [updatedLines] = await Promise.all([
        api.listLines(selectedFactoryId),
        loadFactories(),
      ]);
      setLines(updatedLines);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create line.");
    }
  };

  const selectedFactory = factories.find((f) => f.id === selectedFactoryId);

  return (
    <AppShell
      title="Factory & Line"
      subtitle={
        isAdmin
          ? "Manage factory sites and production lines"
          : "View registered factories and production lines (read-only)"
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

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Factories Panel */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <FactoryIcon className="h-4 w-4 text-blue-600" />
              Factories ({factories.length})
            </h2>

            <div className="space-y-2">
              {factories.length === 0 ? (
                <p className="rounded-lg bg-slate-50 py-6 text-center text-xs text-slate-500">
                  No factories registered yet.
                </p>
              ) : (
                factories.map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    onClick={() => setSelectedFactoryId(f.id)}
                    className={`flex w-full items-center justify-between rounded-lg border px-4 py-3 text-left transition ${
                      f.id === selectedFactoryId
                        ? "border-blue-500 bg-blue-50/70"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{f.name}</p>
                      <p className="font-mono text-xs text-slate-500">{f.code}</p>
                    </div>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                      {f.line_count} line{f.line_count === 1 ? "" : "s"}
                    </span>
                  </button>
                ))
              )}
            </div>

            {isAdmin && (
              <form
                onSubmit={handleCreateFactory}
                className="space-y-3 border-t border-slate-100 pt-4"
              >
                <p className="text-xs font-semibold text-slate-700">Add New Factory</p>
                <div className="grid gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={newFactoryName}
                    onChange={(e) => setNewFactoryName(e.target.value)}
                    placeholder="Factory Name (e.g. Factory A)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    required
                    value={newFactoryCode}
                    onChange={(e) => setNewFactoryCode(e.target.value)}
                    placeholder="Code (e.g. FAC-A)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Create Factory
                </button>
              </form>
            )}
          </div>

          {/* Lines Panel */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">
              Production Lines
              {selectedFactory && (
                <span className="ml-1.5 font-normal text-slate-500">
                  — {selectedFactory.name}
                </span>
              )}
            </h2>

            {!selectedFactory ? (
              <p className="rounded-lg bg-slate-50 py-6 text-center text-xs text-slate-500">
                Select a factory to view its lines.
              </p>
            ) : (
              <>
                <div className="space-y-2">
                  {lines.length === 0 ? (
                    <p className="rounded-lg bg-slate-50 py-6 text-center text-xs text-slate-500">
                      No lines added to {selectedFactory.name} yet.
                    </p>
                  ) : (
                    lines.map((l) => (
                      <div
                        key={l.id}
                        className="flex items-center justify-between rounded-lg border border-slate-200 px-4 py-2.5"
                      >
                        <div>
                          <p className="text-sm font-medium text-slate-900">{l.name}</p>
                          <p className="font-mono text-xs text-slate-500">{l.code}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {isAdmin && (
                  <form
                    onSubmit={handleCreateLine}
                    className="space-y-3 border-t border-slate-100 pt-4"
                  >
                    <p className="text-xs font-semibold text-slate-700">
                      Add Line to {selectedFactory.name}
                    </p>
                    <div className="grid gap-2 sm:grid-cols-2">
                      <input
                        type="text"
                        required
                        value={newLineName}
                        onChange={(e) => setNewLineName(e.target.value)}
                        placeholder="Line Name (e.g. Line 01)"
                        className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                      <input
                        type="text"
                        required
                        value={newLineCode}
                        onChange={(e) => setNewLineCode(e.target.value)}
                        placeholder="Code (e.g. L01)"
                        className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                    <button
                      type="submit"
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-700"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Add Line
                    </button>
                  </form>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
