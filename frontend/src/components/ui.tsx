"use client";

/** Shared UI primitives — the PrecisionOS component kit. */

import clsx from "clsx";
import { Loader2 } from "lucide-react";
import { ReactNode } from "react";

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx("rounded-2xl border border-edge bg-surface p-5", className)}>
      {children}
    </div>
  );
}

export function SectionTitle({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between">
      <h2 className="text-sm font-semibold uppercase tracking-wider text-ink-muted">{children}</h2>
      {action}
    </div>
  );
}

const badgeStyles: Record<string, string> = {
  neutral: "bg-raised text-ink-secondary",
  accent: "bg-accent-soft text-accent",
  good: "bg-good/15 text-good",
  warn: "bg-warn/15 text-warn",
  serious: "bg-serious/15 text-serious",
  critical: "bg-critical/15 text-critical",
};

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: keyof typeof badgeStyles;
  children: ReactNode;
}) {
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold",
        badgeStyles[tone],
      )}
    >
      {children}
    </span>
  );
}

/** Lab flag → status badge. Text label always present (never color alone). */
export function FlagBadge({ flag }: { flag: "low" | "normal" | "high" | string }) {
  if (flag === "normal") return <Badge tone="good">Normal</Badge>;
  if (flag === "low") return <Badge tone="warn">Low</Badge>;
  return <Badge tone="critical">High</Badge>;
}

export function LevelBadge({ level }: { level: string }) {
  if (level === "important") return <Badge tone="critical">Important</Badge>;
  if (level === "attention") return <Badge tone="warn">Attention</Badge>;
  return <Badge tone="accent">Info</Badge>;
}

export function Button({
  children,
  onClick,
  type = "button",
  variant = "primary",
  disabled,
  className,
}: {
  children: ReactNode;
  onClick?: () => void;
  type?: "button" | "submit";
  variant?: "primary" | "ghost" | "danger";
  disabled?: boolean;
  className?: string;
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50",
        variant === "primary" && "bg-accent text-white hover:bg-accent/85",
        variant === "ghost" && "border border-edge bg-transparent text-ink-secondary hover:bg-raised hover:text-ink",
        variant === "danger" && "bg-critical/15 text-critical hover:bg-critical/25",
        className,
      )}
    >
      {children}
    </button>
  );
}

export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={clsx(
        "w-full rounded-lg border border-edge bg-raised px-3 py-2 text-sm text-ink placeholder:text-ink-muted",
        "focus:border-accent focus:outline-none focus:ring-1 focus:ring-accent",
        props.className,
      )}
    />
  );
}

export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-10 text-ink-muted">
      <Loader2 className="h-5 w-5 animate-spin" />
      {label && <span className="text-sm">{label}</span>}
    </div>
  );
}

export function EmptyState({ icon, title, hint }: { icon: ReactNode; title: string; hint?: string }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-2xl border border-dashed border-edge py-12 text-center">
      <div className="text-ink-muted">{icon}</div>
      <p className="text-sm font-medium text-ink-secondary">{title}</p>
      {hint && <p className="max-w-sm text-xs text-ink-muted">{hint}</p>}
    </div>
  );
}

/**
 * Minimal, safe markdown renderer for agent output (headings, bold, italics,
 * lists). Builds React nodes — no innerHTML.
 */
export function Markdown({ text }: { text: string }) {
  const renderInline = (line: string, key: number): ReactNode => {
    const parts: ReactNode[] = [];
    // **bold** and _italic_ segments
    const regex = /(\*\*[^*]+\*\*|_[^_]+_)/g;
    let last = 0;
    let match: RegExpExecArray | null;
    let i = 0;
    while ((match = regex.exec(line)) !== null) {
      if (match.index > last) parts.push(line.slice(last, match.index));
      const token = match[0];
      if (token.startsWith("**")) parts.push(<strong key={`${key}-${i++}`}>{token.slice(2, -2)}</strong>);
      else parts.push(<em key={`${key}-${i++}`}>{token.slice(1, -1)}</em>);
      last = match.index + token.length;
    }
    if (last < line.length) parts.push(line.slice(last));
    return parts;
  };

  const blocks: ReactNode[] = [];
  let listItems: ReactNode[] = [];
  let ordered = false;
  const flushList = (key: string) => {
    if (listItems.length === 0) return;
    blocks.push(ordered ? <ol key={key}>{listItems}</ol> : <ul key={key}>{listItems}</ul>);
    listItems = [];
  };

  text.split("\n").forEach((rawLine, index) => {
    const line = rawLine.trimEnd();
    const bullet = line.match(/^\s*[-•]\s+(.*)/);
    const numbered = line.match(/^\s*(\d+)\.\s+(.*)/);
    const heading = line.match(/^#{1,3}\s+(.*)/);
    if (bullet) {
      if (listItems.length && ordered) flushList(`l${index}`);
      ordered = false;
      listItems.push(<li key={index}>{renderInline(bullet[1], index)}</li>);
    } else if (numbered) {
      if (listItems.length && !ordered) flushList(`l${index}`);
      ordered = true;
      listItems.push(<li key={index}>{renderInline(numbered[2], index)}</li>);
    } else {
      flushList(`l${index}`);
      if (heading) blocks.push(<h3 key={index}>{renderInline(heading[1], index)}</h3>);
      else if (line.trim().length > 0) blocks.push(<p key={index}>{renderInline(line, index)}</p>);
    }
  });
  flushList("tail");

  return <div className="prose-clinical text-sm text-ink-secondary">{blocks}</div>;
}
