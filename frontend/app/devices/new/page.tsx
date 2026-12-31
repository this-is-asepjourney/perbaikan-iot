"use client";

import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { AppShell } from "@/components/common/AppShell";
import { DeviceForm, type DeviceFormValues } from "@/components/devices/DeviceForm";

export default function NewDevicePage() {
  const router = useRouter();

  const handleSubmit = async (values: DeviceFormValues) => {
    const created = await api.registerDevice({
      mcid: values.mcid || null,
      mac_address: values.mac_address || null,
      factory_id: values.factory_id,
      line_id: values.line_id,
      status: values.status,
      notes: values.notes || null,
    });
    router.push(`/devices/${created.id}`);
  };

  return (
    <AppShell
      title="Register New Device"
      subtitle="Each device has one unique identity and can have multiple repair records"
    >
      <div className="mx-auto max-w-2xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <DeviceForm
          submitLabel="Register Device"
          onSubmit={handleSubmit}
          onCancel={() => router.push("/devices")}
        />
      </div>
    </AppShell>
  );
}
