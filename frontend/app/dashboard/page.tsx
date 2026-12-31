import { AppShell } from "@/components/common/AppShell";
import { DashboardView } from "@/components/dashboard/DashboardView";

export default function DashboardPage() {
  return (
    <AppShell
      title="Dashboard"
      subtitle="Overview of registered IoT devices and repair activities"
    >
      <DashboardView />
    </AppShell>
  );
}
