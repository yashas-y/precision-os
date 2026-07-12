"use client";

/** Patient overview dashboard — the "one screen" summary. */

import { InsightCard, TimelineList, TrialCard } from "@/components/cards";
import { Sparkline } from "@/components/charts";
import { Badge, Card, FlagBadge, SectionTitle, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";
import type { DashboardSummary } from "@/lib/types";
import { Activity, ArrowDownRight, ArrowUpRight, CheckCircle2, FileText, Minus, Pill } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

const DIRECTION_ICON = { rising: ArrowUpRight, falling: ArrowDownRight, stable: Minus };

export default function OverviewPage({ params }: { params: { id: string } }) {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () =>
    api<DashboardSummary>(`/patients/${params.id}/dashboard`).then(setData).catch((e) => setError(e.message));
  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.id]);

  if (error) return <p className="text-sm text-critical">{error}</p>;
  if (!data) return <Spinner label="Assembling the health picture…" />;

  const stats = [
    { label: "Abnormal analytes", value: data.abnormal_lab_count, icon: Activity, href: `/p/${params.id}/labs` },
    { label: "Active medications", value: data.active_medication_count, icon: Pill, href: `/p/${params.id}/medications` },
    { label: "Documents", value: data.document_count, icon: FileText, href: `/p/${params.id}/documents` },
    { label: "Pending follow-ups", value: data.pending_followups.length, icon: CheckCircle2, href: "#followups" },
  ];

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
        <p className="mt-1 text-sm text-ink-muted">
          What the agents are watching across {data.patient.name.split(" ")[0]}&apos;s records.
        </p>
      </header>

      {/* Stat tiles */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, href }) => (
          <Link key={label} href={href}>
            <Card className="transition-colors hover:border-accent/50">
              <Icon className="h-4 w-4 text-ink-muted" />
              <p className="mt-2 text-3xl font-bold tabular-nums">{value}</p>
              <p className="mt-0.5 text-xs text-ink-muted">{label}</p>
            </Card>
          </Link>
        ))}
      </div>

      {/* Key lab trends */}
      <section>
        <SectionTitle
          action={
            <Link href={`/p/${params.id}/labs`} className="text-xs font-semibold text-accent hover:underline">
              All labs →
            </Link>
          }
        >
          Key lab trends
        </SectionTitle>
        <Card className="divide-y divide-edge p-0">
          {data.key_trends.map((trend) => {
            const Dir = DIRECTION_ICON[trend.direction];
            return (
              <Link
                key={trend.analyte}
                href={`/p/${params.id}/labs?focus=${trend.analyte}`}
                className="flex items-center gap-4 px-5 py-3 transition-colors hover:bg-raised"
              >
                <div className="w-44 shrink-0">
                  <p className="text-sm font-semibold">{trend.display_name}</p>
                  <p className="text-xs text-ink-muted">{trend.points.length} measurements</p>
                </div>
                <div className="w-32 shrink-0">
                  <p className="text-sm font-bold tabular-nums">
                    {trend.latest_value} <span className="text-xs font-normal text-ink-muted">{trend.unit}</span>
                  </p>
                  <p className="flex items-center gap-1 text-xs text-ink-muted">
                    <Dir className="h-3 w-3" /> {trend.direction}
                  </p>
                </div>
                <FlagBadge flag={trend.latest_flag} />
                <div className="ml-auto">
                  <Sparkline trend={trend} />
                </div>
              </Link>
            );
          })}
        </Card>
      </section>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* AI insights */}
        <section>
          <SectionTitle>Recent AI insights</SectionTitle>
          <div className="space-y-4">
            {data.recent_insights.map((insight) => (
              <InsightCard key={insight.id} insight={insight} />
            ))}
          </div>
        </section>

        <div className="space-y-8">
          {/* Follow-ups */}
          <section id="followups">
            <SectionTitle>Pending follow-ups</SectionTitle>
            <Card className="divide-y divide-edge p-0">
              {data.pending_followups.map((f) => (
                <div key={f.id} className="flex items-start justify-between gap-3 px-5 py-3">
                  <div>
                    <p className="text-sm font-semibold">{f.title}</p>
                    <p className="mt-0.5 text-xs text-ink-muted">{f.detail}</p>
                  </div>
                  <Badge tone="neutral">{fmtDate(f.due_date, { month: "short", day: "numeric" })}</Badge>
                </div>
              ))}
              {data.pending_followups.length === 0 && (
                <p className="px-5 py-4 text-sm text-ink-muted">Nothing pending — nice.</p>
              )}
            </Card>
          </section>

          {/* Trials */}
          <section>
            <SectionTitle
              action={
                <Link href={`/p/${params.id}/trials`} className="text-xs font-semibold text-accent hover:underline">
                  All matches →
                </Link>
              }
            >
              Clinical trial matches
            </SectionTitle>
            <div className="space-y-4">
              {data.trial_matches.slice(0, 2).map((trial) => (
                <TrialCard key={trial.id} trial={trial} />
              ))}
            </div>
          </section>
        </div>
      </div>

      {/* Recent events */}
      <section>
        <SectionTitle
          action={
            <Link href={`/p/${params.id}/timeline`} className="text-xs font-semibold text-accent hover:underline">
              Full timeline →
            </Link>
          }
        >
          Recent events
        </SectionTitle>
        <Card>
          <TimelineList events={data.recent_events} />
        </Card>
      </section>
    </div>
  );
}
