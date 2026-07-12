"use client";

/** Patient workspace shell: sidebar navigation + safety footer. */

import { api, age, setToken } from "@/lib/api";
import type { Patient } from "@/lib/types";
import clsx from "clsx";
import {
  Activity,
  Calendar,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  MessageSquareText,
  Pill,
  ShieldAlert,
  Sparkles,
  Users,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const NAV = [
  { slug: "", label: "Overview", icon: LayoutDashboard },
  { slug: "/labs", label: "Lab Trends", icon: Activity },
  { slug: "/chat", label: "AI Chat", icon: MessageSquareText },
  { slug: "/timeline", label: "Timeline", icon: Calendar },
  { slug: "/documents", label: "Documents", icon: FileText },
  { slug: "/medications", label: "Medications", icon: Pill },
  { slug: "/risks", label: "Risk Overview", icon: ShieldAlert },
  { slug: "/trials", label: "Clinical Trials", icon: FlaskConical },
];

export function PatientShell({ patientId, children }: { patientId: string; children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [patient, setPatient] = useState<Patient | null>(null);

  useEffect(() => {
    api<Patient>(`/patients/${patientId}`).then(setPatient).catch(() => router.push("/patients"));
  }, [patientId, router]);

  const base = `/p/${patientId}`;

  return (
    <div className="flex min-h-screen">
      <aside className="fixed inset-y-0 flex w-60 flex-col border-r border-edge bg-surface/60 backdrop-blur">
        <Link href="/patients" className="flex items-center gap-2 px-5 py-5">
          <Sparkles className="h-5 w-5 text-accent" />
          <span className="text-[15px] font-bold tracking-tight">
            Precision<span className="text-accent">OS</span>
          </span>
        </Link>

        {patient && (
          <div className="mx-3 mb-3 rounded-xl border border-edge bg-raised px-3 py-2.5">
            <p className="truncate text-sm font-semibold">{patient.name}</p>
            <p className="text-xs text-ink-muted">
              {age(patient.date_of_birth) ?? "—"} yrs · {patient.sex}
            </p>
          </div>
        )}

        <nav className="flex-1 space-y-0.5 px-3">
          {NAV.map(({ slug, label, icon: Icon }) => {
            const href = `${base}${slug}`;
            const active = slug === "" ? pathname === base : pathname.startsWith(href);
            return (
              <Link
                key={slug}
                href={href}
                className={clsx(
                  "flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors",
                  active ? "bg-accent-soft text-accent" : "text-ink-secondary hover:bg-raised hover:text-ink",
                )}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="space-y-0.5 border-t border-edge p-3">
          <Link
            href="/patients"
            className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-ink-secondary hover:bg-raised hover:text-ink"
          >
            <Users className="h-4 w-4" /> Switch patient
          </Link>
          <button
            onClick={() => {
              setToken(null);
              router.push("/login");
            }}
            className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-ink-secondary hover:bg-raised hover:text-ink"
          >
            <LogOut className="h-4 w-4" /> Sign out
          </button>
        </div>
      </aside>

      <div className="ml-60 flex-1">
        <main className="mx-auto max-w-6xl px-8 py-8">{children}</main>
        <footer className="mx-auto max-w-6xl px-8 pb-8">
          <p className="rounded-xl border border-edge bg-surface px-4 py-3 text-center text-xs text-ink-muted">
            PrecisionOS provides educational information from your records and published sources — it does not
            diagnose or replace medical advice. Always consult a licensed healthcare professional.
          </p>
        </footer>
      </div>
    </div>
  );
}

/** Redirect to /login when no token is present (client-side auth guard). */
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (!localStorage.getItem("precisionos_token")) router.replace("/login");
    else setReady(true);
  }, [router]);
  if (!ready) return null;
  return <>{children}</>;
}
