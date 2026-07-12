"use client";

/** Clinical Trials — matches with reasons, refreshable from ClinicalTrials.gov. */

import { TrialCard } from "@/components/cards";
import { Button, EmptyState, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import type { TrialMatch } from "@/lib/types";
import { FlaskConical, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

export default function TrialsPage({ params }: { params: { id: string } }) {
  const [trials, setTrials] = useState<TrialMatch[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(
    () => api<TrialMatch[]>(`/patients/${params.id}/trials`).then(setTrials),
    [params.id],
  );
  useEffect(() => {
    load();
  }, [load]);

  const refresh = async () => {
    setRefreshing(true);
    try {
      const fresh = await api<TrialMatch[]>(`/patients/${params.id}/trials/refresh`, { method: "POST" });
      setTrials(fresh);
    } finally {
      setRefreshing(false);
    }
  };

  if (!trials) return <Spinner label="Loading trial matches…" />;

  return (
    <div className="space-y-6">
      <header className="flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Clinical Trial Matches</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Recruiting studies matched to this profile, with the reason for each match.
          </p>
        </div>
        <Button variant="ghost" onClick={refresh} disabled={refreshing}>
          <RefreshCw className={refreshing ? "h-4 w-4 animate-spin" : "h-4 w-4"} />
          {refreshing ? "Searching…" : "Refresh from ClinicalTrials.gov"}
        </Button>
      </header>

      {trials.length === 0 ? (
        <EmptyState
          icon={<FlaskConical className="h-8 w-8" />}
          title="No trial matches yet"
          hint="Add conditions to the profile or upload labs, then refresh."
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {trials.map((trial) => (
            <TrialCard key={trial.id} trial={trial} />
          ))}
        </div>
      )}

      <p className="text-xs text-ink-muted">
        Matching is educational — eligibility criteria include details PrecisionOS cannot verify (location, exact
        history). The study team makes the final determination.
      </p>
    </div>
  );
}
