"use client";

/** Domain cards: insights, citations, timeline entries, trials. */

import { fmtDate } from "@/lib/api";
import type { Citation, Insight, TimelineEvent, TrialMatch } from "@/lib/types";
import {
  Activity,
  BookOpenCheck,
  Calendar,
  ExternalLink,
  FileText,
  FlaskConical,
  Pill,
  ShieldAlert,
  Sparkles,
  Stethoscope,
  Syringe,
} from "lucide-react";
import { Badge, Card, LevelBadge, Markdown } from "./ui";

const AGENT_LABELS: Record<string, string> = {
  lab_analysis: "Lab Analysis Agent",
  medication: "Medication Agent",
  timeline: "Timeline Agent",
  literature: "Literature Agent",
  risk: "Risk Assessment Agent",
  trials: "Clinical Trial Agent",
  care_planning: "Care Planning Agent",
};

export function CitationList({ citations }: { citations: Citation[] }) {
  if (!citations?.length) return null;
  return (
    <div className="mt-3 space-y-1 border-t border-edge pt-3">
      <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
        <BookOpenCheck className="h-3.5 w-3.5" /> Sources
      </p>
      {citations.map((c, i) => (
        <a
          key={i}
          href={c.url}
          target="_blank"
          rel="noreferrer"
          className="group flex items-start gap-1.5 text-xs text-ink-muted hover:text-accent"
        >
          <span className="mt-0.5 shrink-0 rounded bg-raised px-1 font-mono text-[10px] text-ink-muted group-hover:text-accent">
            {i + 1}
          </span>
          <span>
            {c.title} <span className="text-ink-muted/70">— {c.source}</span>
            <ExternalLink className="ml-1 inline h-3 w-3 opacity-0 transition-opacity group-hover:opacity-100" />
          </span>
        </a>
      ))}
    </div>
  );
}

export function InsightCard({ insight }: { insight: Insight }) {
  return (
    <Card>
      <div className="mb-2 flex items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-accent">
            <Sparkles className="h-3.5 w-3.5" />
            {AGENT_LABELS[insight.agent] ?? insight.agent}
          </p>
          <h3 className="mt-1 text-[15px] font-semibold leading-snug">{insight.title}</h3>
        </div>
        <LevelBadge level={insight.level} />
      </div>
      <Markdown text={insight.body} />
      <CitationList citations={insight.citations} />
      <p className="mt-3 text-[11px] text-ink-muted">{fmtDate(insight.created_at)}</p>
    </Card>
  );
}

const EVENT_ICONS: Record<string, typeof Activity> = {
  lab_draw: Activity,
  imaging: FileText,
  visit: Stethoscope,
  medication_started: Pill,
  medication_stopped: Pill,
  vaccination: Syringe,
  document: FileText,
};

export function TimelineList({ events }: { events: TimelineEvent[] }) {
  return (
    <ol className="relative ml-2 space-y-6 border-l border-edge pl-6">
      {events.map((event) => {
        const Icon = EVENT_ICONS[event.event_type] ?? Calendar;
        const accent =
          event.severity === "important" ? "text-critical" : event.severity === "attention" ? "text-warn" : "text-accent";
        return (
          <li key={event.id} className="relative">
            <span className="absolute -left-[35px] flex h-[18px] w-[18px] items-center justify-center rounded-full border border-edge bg-surface">
              <span className={`h-2 w-2 rounded-full bg-current ${accent}`} />
            </span>
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <time className="text-xs font-medium tabular-nums text-ink-muted">{fmtDate(event.occurred_at)}</time>
              <Badge tone="neutral">
                <Icon className="h-3 w-3" />
                {event.event_type.replace(/_/g, " ")}
              </Badge>
            </div>
            <p className="mt-1 text-sm font-semibold">{event.title}</p>
            {event.description && <p className="mt-0.5 text-[13px] leading-relaxed text-ink-secondary">{event.description}</p>}
          </li>
        );
      })}
    </ol>
  );
}

export function TrialCard({ trial }: { trial: TrialMatch }) {
  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
          <FlaskConical className="h-3.5 w-3.5" /> {trial.nct_id} · {trial.phase}
        </p>
        <Badge tone="accent">{Math.round(trial.score * 100)}% match</Badge>
      </div>
      <h3 className="mt-2 text-[15px] font-semibold leading-snug">{trial.title}</h3>
      <p className="mt-2 text-[13px] leading-relaxed text-ink-secondary">
        <ShieldAlert className="mr-1 inline h-3.5 w-3.5 text-accent" />
        Matched because: {trial.match_reason}
      </p>
      <div className="mt-3 flex items-center justify-between">
        <Badge tone="good">{trial.status}</Badge>
        <a href={trial.url} target="_blank" rel="noreferrer" className="text-xs font-semibold text-accent hover:underline">
          View on ClinicalTrials.gov →
        </a>
      </div>
    </Card>
  );
}
