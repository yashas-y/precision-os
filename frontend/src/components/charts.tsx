"use client";

/**
 * Chart components (Recharts). Design rules applied:
 * - one y-axis, 2px lines, recessive hairline grid, reference range as a
 *   subtle band (not a colored line)
 * - crosshair tooltip by default; identity via title (single series → no legend)
 * - status colors mark out-of-range points, always paired with text in the tooltip
 */

import { fmtDate } from "@/lib/api";
import type { LabTrend } from "@/lib/types";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const COLORS = {
  line: "#3987e5",
  grid: "#23262e",
  axis: "#7c8494",
  band: "rgba(57,135,229,0.07)",
  low: "#fab219",
  high: "#d03b3b",
  normal: "#3987e5",
};

interface Point {
  date: string;
  ts: number;
  value: number;
  flag: string;
}

function toPoints(trend: LabTrend): Point[] {
  return trend.points.map((p) => ({
    date: fmtDate(p.collected_at, { month: "short", year: "2-digit" }),
    ts: new Date(p.collected_at).getTime(),
    value: p.value,
    flag: p.flag,
  }));
}

function TrendTooltip({ active, payload, trend }: { active?: boolean; payload?: any[]; trend: LabTrend }) {
  if (!active || !payload?.length) return null;
  const point: Point = payload[0].payload;
  return (
    <div className="rounded-lg border border-edge bg-raised px-3 py-2 text-xs shadow-xl">
      <p className="text-ink-muted">{point.date}</p>
      <p className="mt-0.5 font-semibold text-ink">
        {point.value} {trend.unit}
        {point.flag !== "normal" && (
          <span className={point.flag === "high" ? "ml-1.5 text-critical" : "ml-1.5 text-warn"}>
            {point.flag.toUpperCase()}
          </span>
        )}
      </p>
    </div>
  );
}

/** Full lab trend chart with reference-range band. */
export function LabTrendChart({ trend, height = 220 }: { trend: LabTrend; height?: number }) {
  const data = toPoints(trend);
  const values = data.map((d) => d.value);
  const bounds = [...values, trend.ref_low ?? Infinity, trend.ref_high ?? -Infinity].filter(Number.isFinite);
  const min = Math.min(...bounds);
  const max = Math.max(...bounds);
  const pad = (max - min || 1) * 0.15;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid stroke={COLORS.grid} strokeDasharray="0" vertical={false} />
        <XAxis
          dataKey="date"
          tick={{ fill: COLORS.axis, fontSize: 11 }}
          axisLine={{ stroke: COLORS.grid }}
          tickLine={false}
        />
        <YAxis
          domain={[Math.max(0, min - pad), max + pad]}
          tick={{ fill: COLORS.axis, fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={48}
        />
        {trend.ref_low !== null && trend.ref_high !== null && (
          <ReferenceArea y1={trend.ref_low} y2={trend.ref_high} fill={COLORS.band} stroke="none" />
        )}
        <Tooltip
          content={<TrendTooltip trend={trend} />}
          cursor={{ stroke: COLORS.axis, strokeWidth: 1, strokeDasharray: "3 3" }}
        />
        <Line
          type="monotone"
          dataKey="value"
          stroke={COLORS.line}
          strokeWidth={2}
          dot={({ cx, cy, payload, index }: any) => (
            <circle
              key={index}
              cx={cx}
              cy={cy}
              r={3.5}
              fill={payload.flag === "normal" ? COLORS.normal : payload.flag === "low" ? COLORS.low : COLORS.high}
              stroke="#14161c"
              strokeWidth={2}
            />
          )}
          activeDot={{ r: 5.5, strokeWidth: 2, stroke: "#14161c" }}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Compact sparkline for dashboard stat rows. */
export function Sparkline({ trend, width = 120, height = 36 }: { trend: LabTrend; width?: number; height?: number }) {
  const data = toPoints(trend);
  if (data.length < 2) return <div style={{ width, height }} />;
  const color = trend.latest_flag === "normal" ? COLORS.line : trend.latest_flag === "low" ? COLORS.low : COLORS.high;
  return (
    <LineChart width={width} height={height} data={data} margin={{ top: 4, right: 2, bottom: 2, left: 2 }}>
      <Line type="monotone" dataKey="value" stroke={color} strokeWidth={1.5} dot={false} isAnimationActive={false} />
      <Tooltip content={<TrendTooltip trend={trend} />} cursor={false} />
    </LineChart>
  );
}
