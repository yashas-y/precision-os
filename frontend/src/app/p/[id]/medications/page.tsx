"use client";

/** Medications — active/past list + interaction alerts + med timeline. */

import { CitationList } from "@/components/cards";
import { Badge, Card, SectionTitle, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";
import type { Interaction, Medication } from "@/lib/types";
import { AlertTriangle, Pill } from "lucide-react";
import { useEffect, useState } from "react";

const SEVERITY_TONE = { major: "critical", moderate: "warn", minor: "neutral" } as const;

export default function MedicationsPage({ params }: { params: { id: string } }) {
  const [meds, setMeds] = useState<Medication[] | null>(null);
  const [interactions, setInteractions] = useState<Interaction[]>([]);

  useEffect(() => {
    api<Medication[]>(`/patients/${params.id}/medications`).then(setMeds);
    api<Interaction[]>(`/patients/${params.id}/medications/interactions`).then(setInteractions);
  }, [params.id]);

  if (!meds) return <Spinner label="Loading medications…" />;
  const active = meds.filter((m) => m.active);
  const past = meds.filter((m) => !m.active);

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Medications</h1>
        <p className="mt-1 text-sm text-ink-muted">
          {active.length} active · interactions checked against FDA labeling
        </p>
      </header>

      {interactions.length > 0 && (
        <section>
          <SectionTitle>Interaction alerts</SectionTitle>
          <div className="space-y-3">
            {interactions.map((ix, i) => (
              <Card key={i} className="border-l-2 border-l-warn">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-warn" />
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-semibold">
                        {ix.drug_a} + {ix.drug_b}
                      </p>
                      <Badge tone={SEVERITY_TONE[ix.severity]}>{ix.severity}</Badge>
                    </div>
                    <p className="mt-1 text-[13px] leading-relaxed text-ink-secondary">{ix.description}</p>
                    <CitationList citations={ix.citations} />
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </section>
      )}

      <section>
        <SectionTitle>Active</SectionTitle>
        <div className="grid gap-4 sm:grid-cols-2">
          {active.map((med) => (
            <Card key={med.id}>
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-soft text-accent">
                  <Pill className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-sm font-semibold">
                    {med.name} <span className="font-normal text-ink-muted">{med.dosage}</span>
                  </p>
                  <p className="text-xs text-ink-muted">{med.frequency}</p>
                </div>
              </div>
              <dl className="mt-3 space-y-1 text-xs text-ink-muted">
                {med.purpose && (
                  <div className="flex justify-between">
                    <dt>Purpose</dt>
                    <dd className="text-ink-secondary">{med.purpose}</dd>
                  </div>
                )}
                <div className="flex justify-between">
                  <dt>Started</dt>
                  <dd className="text-ink-secondary">{fmtDate(med.started_at)}</dd>
                </div>
                {med.prescriber && (
                  <div className="flex justify-between">
                    <dt>Prescriber</dt>
                    <dd className="text-ink-secondary">{med.prescriber}</dd>
                  </div>
                )}
              </dl>
            </Card>
          ))}
        </div>
      </section>

      {past.length > 0 && (
        <section>
          <SectionTitle>Past</SectionTitle>
          <Card className="divide-y divide-edge p-0">
            {past.map((med) => (
              <div key={med.id} className="flex items-center justify-between px-5 py-3">
                <p className="text-sm text-ink-secondary">
                  {med.name} {med.dosage}
                </p>
                <p className="text-xs text-ink-muted">
                  {fmtDate(med.started_at)} — {fmtDate(med.stopped_at)}
                </p>
              </div>
            ))}
          </Card>
        </section>
      )}
    </div>
  );
}
