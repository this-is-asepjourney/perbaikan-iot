"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  CalendarClock,
  ClipboardList,
  Cpu,
  Factory,
  FileSpreadsheet,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  QrCode,
  Settings,
  Ticket,
  Users,
  Wrench,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { AaronStatus } from "@/lib/types";
import { AuthGuard } from "./AuthGuard";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Scan & New Repair", href: "/repairs/new", icon: QrCode },
  { label: "Repair Tickets", href: "/tickets", icon: Ticket },
  { label: "Maintenance", href: "/maintenance", icon: CalendarClock },
  { label: "Repair Plan", href: "/plan", icon: ClipboardList },
  { label: "Device Registry", href: "/devices", icon: Cpu },
  { label: "Repair Records", href: "/repairs", icon: Wrench },
  { label: "Reports & Export", href: "/reports", icon: FileSpreadsheet },
  { label: "Factory & Line", href: "/factories", icon: Factory },
  { label: "User Management", href: "/users", icon: Users, adminOnly: true },
  { label: "Settings & Audit", href: "/settings", icon: Settings, adminOnly: true },
];

interface AppShellProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  adminOnly?: boolean;
  actions?: React.ReactNode;
}

export function AppShell({
  children,
  title,
  subtitle,
  adminOnly = false,
  actions,
}: AppShellProps) {
  const { user, isAdmin, logout } = useAuth();
  const pathname = usePathname();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarHidden, setSidebarHidden] = useState(false);
  const [aaronStatus, setAaronStatus] = useState<AaronStatus | null>(null);
  const [aaronLoading, setAaronLoading] = useState(true);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("iot_sidebar_hidden");
      if (saved === "1") setSidebarHidden(true);
    } catch {
      // ignore storage errors
    }
  }, []);

  const toggleDesktopSidebar = () => {
    setSidebarHidden((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem("iot_sidebar_hidden", next ? "1" : "0");
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  useEffect(() => {
    let active = true;
    api
      .getAaronStatus()
      .then((res) => {
        if (active) setAaronStatus(res);
      })
      .catch(() => {
        if (active) setAaronStatus(null);
      })
      .finally(() => {
        if (active) setAaronLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const visibleItems = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin);

  const isActive = (href: string) => {
    if (href === "/dashboard") return pathname === "/dashboard";
    if (href === "/repairs") {
      return pathname === "/repairs" || (pathname.startsWith("/repairs/") && pathname !== "/repairs/new");
    }
    return pathname === href || pathname.startsWith(`${href}/`);
  };

  return (
    <AuthGuard adminOnly={adminOnly}>
      <div className="flex min-h-screen bg-slate-50">
        {sidebarOpen && (
          <div
            className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        <aside
          className={`fixed inset-y-0 left-0 z-40 flex flex-col bg-slate-900 text-slate-100 transition-all duration-200 lg:static ${
            sidebarOpen ? "w-64 translate-x-0" : "w-64 -translate-x-full"
          } ${
            sidebarHidden
              ? "lg:w-0 lg:translate-x-0 lg:overflow-hidden lg:border-0"
              : "lg:w-64 lg:translate-x-0"
          }`}
        >
          <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
            <Link href="/dashboard" className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
                <Wrench className="h-4 w-4" />
              </div>
              <div className="leading-tight">
                <p className="text-sm font-semibold tracking-tight">IoT Repair</p>
                <p className="text-[11px] text-slate-400">Management v1.0</p>
              </div>
            </Link>
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
              aria-label="Close menu"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
            {visibleItems.map((item) => {
              const Icon = item.icon;
              const active = isActive(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setSidebarOpen(false)}
                  className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    active
                      ? "bg-blue-600 text-white shadow-sm"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="border-t border-slate-800 p-4">
            <div className="mb-3 flex items-center justify-between">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-white">
                  {user?.full_name || user?.username}
                </p>
                <p className="text-xs capitalize text-slate-400">{user?.role}</p>
              </div>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">
                {user?.role === "admin" ? "ADM" : "TECH"}
              </span>
            </div>
            <button
              type="button"
              onClick={logout}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 py-3 lg:px-8">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
                aria-label="Open menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <button
                type="button"
                onClick={toggleDesktopSidebar}
                className="hidden rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 lg:inline-flex"
                title={sidebarHidden ? "Tampilkan Sidebar" : "Sembunyikan Sidebar"}
                aria-label={sidebarHidden ? "Show sidebar" : "Hide sidebar"}
              >
                {sidebarHidden ? (
                  <PanelLeftOpen className="h-4 w-4" />
                ) : (
                  <PanelLeftClose className="h-4 w-4" />
                )}
              </button>
              <div className="min-w-0">
                {title && <h1 className="truncate text-lg font-semibold text-slate-900">{title}</h1>}
                {subtitle && <p className="truncate text-xs text-slate-500">{subtitle}</p>}
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2.5">
              {(() => {
                if (aaronLoading) {
                  return (
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-500">
                      <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400" />
                      <span className="hidden sm:inline">Aaron Core...</span>
                    </span>
                  );
                }
                if (aaronStatus?.reachable) {
                  return (
                    <span
                      title={`Terhubung ke Aaron API Core (${aaronStatus.base_url})`}
                      className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-700"
                    >
                      <span className="h-2 w-2 rounded-full bg-emerald-500" />
                      <span className="hidden sm:inline">Aaron Core: Connected</span>
                      <span className="sm:hidden">Aaron</span>
                    </span>
                  );
                }
                if (aaronStatus?.configured) {
                  return (
                    <span
                      title={aaronStatus.error || `Aaron API Core tidak terjangkau (${aaronStatus.base_url})`}
                      className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-[11px] font-medium text-red-700"
                    >
                      <span className="h-2 w-2 rounded-full bg-red-500" />
                      <span className="hidden sm:inline">Aaron Core: Offline</span>
                      <span className="sm:hidden">Aaron</span>
                    </span>
                  );
                }
                return (
                  <span
                    title={aaronStatus?.error || "Aaron API Core belum dikonfigurasi"}
                    className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-500"
                  >
                    <span className="h-2 w-2 rounded-full bg-slate-400" />
                    <span className="hidden sm:inline">Aaron Core: Standalone</span>
                    <span className="sm:hidden">Standalone</span>
                  </span>
                );
              })()}
              {actions}
            </div>
          </header>

          <main className="flex-1 p-4 lg:p-8">{children}</main>
        </div>
      </div>
    </AuthGuard>
  );
}
