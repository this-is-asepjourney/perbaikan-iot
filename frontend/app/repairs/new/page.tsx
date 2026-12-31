import { Suspense } from "react";
import { AppShell } from "@/components/common/AppShell";
import { RepairForm } from "@/components/repairs/RepairForm";

export default function NewRepairPage() {
  return (
    <AppShell
      title="Scan & New Repair"
      subtitle="Scan a QR/barcode or enter MCID/MAC to log a new repair event"
    >
      <Suspense
        fallback={
          <div className="py-12 text-center text-sm text-slate-500">Loading repair form...</div>
        }
      >
        <RepairForm />
      </Suspense>
    </AppShell>
  );
}
