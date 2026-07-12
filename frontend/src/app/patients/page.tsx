"use client";

import { RequireAuth } from "@/components/shell";
import { Button, Card, Input, Spinner } from "@/components/ui";
import { api, age, setToken } from "@/lib/api";
import type { Patient } from "@/lib/types";
import { LogOut, Plus, Sparkles, UserRound } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

function PatientsInner() {
  const router = useRouter();
  const [patients, setPatients] = useState<Patient[] | null>(null);
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [dob, setDob] = useState("");
  const [sex, setSex] = useState("female");

  const load = () => api<Patient[]>("/patients").then(setPatients);
  useEffect(() => {
    load();
  }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    const patient = await api<Patient>("/patients", {
      method: "POST",
      body: { name, date_of_birth: dob ? `${dob}T00:00:00Z` : null, sex },
    });
    router.push(`/p/${patient.id}`);
  };

  return (
    <main className="mx-auto max-w-4xl px-6 py-10">
      <header className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="h-6 w-6 text-accent" />
          <h1 className="text-xl font-bold tracking-tight">
            Precision<span className="text-accent">OS</span>
          </h1>
        </div>
        <button
          onClick={() => {
            setToken(null);
            router.push("/login");
          }}
          className="flex items-center gap-2 text-sm text-ink-muted hover:text-ink"
        >
          <LogOut className="h-4 w-4" /> Sign out
        </button>
      </header>

      <h2 className="text-2xl font-bold tracking-tight">Patient profiles</h2>
      <p className="mt-1 text-sm text-ink-muted">
        Each profile is a private workspace where AI agents track health data over time.
      </p>

      {patients === null ? (
        <Spinner label="Loading profiles…" />
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          {patients.map((p) => (
            <Link key={p.id} href={`/p/${p.id}`}>
              <Card className="transition-colors hover:border-accent/50">
                <div className="flex items-center gap-3">
                  <span className="flex h-11 w-11 items-center justify-center rounded-full bg-accent-soft text-accent">
                    <UserRound className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="font-semibold">{p.name}</p>
                    <p className="text-xs text-ink-muted">
                      {age(p.date_of_birth) ?? "—"} yrs · {p.sex}
                      {p.conditions.length > 0 && ` · ${p.conditions.join(", ")}`}
                    </p>
                  </div>
                </div>
              </Card>
            </Link>
          ))}

          {creating ? (
            <Card>
              <form onSubmit={create} className="space-y-3">
                <Input placeholder="Full name" value={name} onChange={(e) => setName(e.target.value)} required />
                <Input type="date" value={dob} onChange={(e) => setDob(e.target.value)} />
                <select
                  value={sex}
                  onChange={(e) => setSex(e.target.value)}
                  className="w-full rounded-lg border border-edge bg-raised px-3 py-2 text-sm focus:border-accent focus:outline-none"
                >
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="unspecified">Unspecified</option>
                </select>
                <div className="flex gap-2">
                  <Button type="submit">Create profile</Button>
                  <Button variant="ghost" onClick={() => setCreating(false)}>
                    Cancel
                  </Button>
                </div>
              </form>
            </Card>
          ) : (
            <button
              onClick={() => setCreating(true)}
              className="flex min-h-[92px] items-center justify-center gap-2 rounded-2xl border border-dashed border-edge text-sm font-semibold text-ink-muted transition-colors hover:border-accent hover:text-accent"
            >
              <Plus className="h-4 w-4" /> New patient profile
            </button>
          )}
        </div>
      )}
    </main>
  );
}

export default function PatientsPage() {
  return (
    <RequireAuth>
      <PatientsInner />
    </RequireAuth>
  );
}
