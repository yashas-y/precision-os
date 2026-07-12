"use client";

/** Lab Trends — interactive per-analyte charts with reference bands. */

import { LabTrendChart } from "@/components/charts";
import { Card, FlagBadge, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";
import type { LabTrend } from "@/lib/types";
import clsx from "clsx";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

export default function LabsPage({ params }: { params: { id: string } }) {
  const searchParams = useSearchParams();
  const [trends, setTrends] = useState<LabTrend[] | null>(null);
  const [selected, setSelected] = useState<string | null>(searchParams.get("focus"));
  const [abnormalOnly, setAbnormalOnly] = useState(false);

  useEffect(() => {
    api<LabTrend[]>(`/patients/${params.id}/labs/trends`).then(setTrends);
  }, [params.id]);

  const visible = useMemo(
    () => (trends ?? []).filter((t) => !abnormalOnly || t.latest_flag !== "normal"),
    [trends, abnormalOnly],
  );
  const current = visible.find((t) => t.analyte === selected) ?? visible[0];

  if (!trends) return <Spinner label="Loading lab history…" />;

  return (
    <div className="space-y-6">
      <header className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Lab Trends</h1>
          <p className="mt-1 text-sm text-ink-muted">
            {trends.length} analytes tracked · shaded band shows the reference range
          </p>
        </div>
        <label className="flex cursor-pointer items-center gap-2 text-sm text-ink-secondary">
          <input
            type="checkbox"
            checked={abnormalOnly}
            onChange={(e) => setAbnormalOnly(e.target.checked)}
            className="h-4 w-4 rounded accent-[#3987e5]"
          />
          Abnormal only
        </label>
      </header>

      <div className="grid gap-6 lg:grid-cols-[280px,1fr]">
        {/* Analyte list */}
        <Card className="max-h-[70vh] divide-y divide-edge overflow-y-auto p-0">
          {visible.map((trend) => (
            <button
              key={trend.analyte}
              onClick={() => setSelected(trend.analyte)}
              className={clsx(
                "flex w-full items-center justify-between gap-2 px-4 py-3 text-left transition-colors",
                current?.analyte === trend.analyte ? "bg-accent-soft" : "hover:bg-raised",
              )}
            >
              <div>
                <p className="text-sm font-semibold">{trend.display_name}</p>
                <p className="text-xs tabular-nums text-ink-muted">
                  {trend.latest_value} {trend.unit}
                </p>
              </div>
              <FlagBadge flag={trend.latest_flag} />
            </button>
          ))}
        </Card>

        {/* Chart + history */}
        {current && (
          <div className="space-y-4">
            <Card>
              <div className="mb-4 flex items-start justify-between">
                <div>
                  <h2 className="text-lg font-bold">{current.display_name}</h2>
                  <p className="text-xs text-ink-muted">
                    Reference:{" "}
                    {current.ref_low !== null && current.ref_high !== null
                      ? `${current.ref_low}–${current.ref_high} ${current.unit}`
                      : current.ref_high !== null
                        ? `< ${current.ref_high} ${current.unit}`
                        : current.ref_low !== null
                          ? `> ${current.ref_low} ${current.unit}`
                          : "varies"}{" "}
                    · ranges vary by lab and individual
                  </p>
                </div>
                <FlagBadge flag={current.latest_flag} />
              </div>
              <LabTrendChart trend={current} height={280} />
            </Card>

            <Card className="p-0">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-edge text-left text-xs uppercase tracking-wider text-ink-muted">
                    <th className="px-4 py-2.5 font-semibold">Date</th>
                    <th className="px-4 py-2.5 font-semibold">Value</th>
                    <th className="px-4 py-2.5 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-edge">
                  {[...current.points].reverse().map((point, i) => (
                    <tr key={i}>
                      <td className="px-4 py-2.5 tabular-nums text-ink-secondary">{fmtDate(point.collected_at)}</td>
                      <td className="px-4 py-2.5 font-semibold tabular-nums">
                        {point.value} <span className="text-xs font-normal text-ink-muted">{current.unit}</span>
                      </td>
                      <td className="px-4 py-2.5">
                        <FlagBadge flag={point.flag} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
