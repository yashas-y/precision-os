"use client";

import { PatientShell, RequireAuth } from "@/components/shell";

export default function PatientLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: { id: string };
}) {
  return (
    <RequireAuth>
      <PatientShell patientId={params.id}>{children}</PatientShell>
    </RequireAuth>
  );
}
