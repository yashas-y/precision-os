"use client";

/** Health Timeline — the full chronological history. */

import { TimelineList } from "@/components/cards";
import { Card, EmptyState, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import type { TimelineEvent } from "@/lib/types";
import clsx from "clsx";
import { Calendar } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "lab_draw", label: "Labs" },
  { key: "imaging", label: "Imaging" },
  { key: "visit", label: "Visits" },
  { key: "medication", label: "Medications" },
];

export default function TimelinePage({ params }: { params: { id: string } }) {
  const [events, setEvents] = useState<TimelineEvent[] | null>(null);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api<TimelineEvent[]>(`/patients/${params.id}/timeline`).then(setEvents);
  }, [params.id]);

  const visible = useMemo(() => {
    if (!events) return [];
    if (filter === "all") return events;
    return events.filter((e) => e.event_type.startsWith(filter));
  }, [events, filter]);

  if (!events) return <Spinner label="Building the timeline…" />;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Health Timeline</h1>
        <p className="mt-1 text-sm text-ink-muted">{events.length} events, newest first</p>
      </header>

      <div className="flex gap-2">
        {FILTERS.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={clsx(
              "rounded-full px-3 py-1.5 text-xs font-semibold transition-colors",
              filter === key ? "bg-accent-soft text-accent" : "border border-edge text-ink-secondary hover:bg-raised",
            )}
          >
            {label}
          </button>
        ))}
      </div>

      {visible.length === 0 ? (
        <EmptyState icon={<Calendar className="h-8 w-8" />} title="No events of this type yet" />
      ) : (
        <Card>
          <TimelineList events={visible} />
        </Card>
      )}
    </div>
  );
}
