"use client";

/** Risk Overview — risk-agent insights + on-demand care-plan generation. */

import { InsightCard } from "@/components/cards";
import { Button, Card, EmptyState, SectionTitle, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import type { Insight } from "@/lib/types";
import { ClipboardList, ShieldAlert, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

export default function RisksPage({ params }: { params: { id: string } }) {
  const [insights, setInsights] = useState<Insight[] | null>(null);
  const [generating, setGenerating] = useState(false);

  const load = useCallback(
    () => api<Insight[]>(`/patients/${params.id}/insights`).then(setInsights),
    [params.id],
  );
  useEffect(() => {
    load();
  }, [load]);

  const generateCarePlan = async () => {
    setGenerating(true);
    try {
      await api(`/patients/${params.id}/care-plan`, { method: "POST" });
      await load();
    } finally {
      setGenerating(false);
    }
  };

  if (!insights) return <Spinner label="Loading risk overview…" />;

  const riskInsights = insights.filter((i) => i.agent === "risk" || i.category === "risk");
  const carePlans = insights.filter((i) => i.category === "care_plan");
  const others = insights.filter((i) => !riskInsights.includes(i) && !carePlans.includes(i));

  return (
    <div className="space-y-8">
      <header className="flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Health Risk Overview</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Signals and uncertainty — never diagnoses. Each item cites its evidence.
          </p>
        </div>
        <Button onClick={generateCarePlan} disabled={generating}>
          <Sparkles className="h-4 w-4" />
          {generating ? "Generating…" : "Generate visit prep"}
        </Button>
      </header>

      <section>
        <SectionTitle>Long-term risk signals</SectionTitle>
        {riskInsights.length === 0 ? (
          <EmptyState
            icon={<ShieldAlert className="h-8 w-8" />}
            title="No risk signals detected in the current data"
            hint="This reflects only what has been uploaded — it is not a clean bill of health."
          />
        ) : (
          <div className="grid gap-4 lg:grid-cols-2">
            {riskInsights.map((insight) => (
              <InsightCard key={insight.id} insight={insight} />
            ))}
          </div>
        )}
      </section>

      {carePlans.length > 0 && (
        <section>
          <SectionTitle>Visit preparation</SectionTitle>
          <div className="space-y-4">
            {carePlans.map((insight) => (
              <InsightCard key={insight.id} insight={insight} />
            ))}
          </div>
        </section>
      )}

      {others.length > 0 && (
        <section>
          <SectionTitle>All agent insights</SectionTitle>
          <div className="grid gap-4 lg:grid-cols-2">
            {others.map((insight) => (
              <InsightCard key={insight.id} insight={insight} />
            ))}
          </div>
        </section>
      )}

      <Card className="flex items-start gap-3">
        <ClipboardList className="mt-0.5 h-5 w-5 shrink-0 text-accent" />
        <p className="text-[13px] leading-relaxed text-ink-secondary">
          <strong className="text-ink">How to read this page:</strong> agents look for patterns that published
          guidelines associate with long-term risk. A signal is a conversation starter for your next appointment,
          not a prediction about you. Absolute risk depends on far more than lab values.
        </p>
      </Card>
    </div>
  );
}
