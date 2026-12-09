"use client";
import type { ReactNode } from "react";
import Link from "next/link";
import { ChevronDown } from "lucide-react";

/** Card tone follows the paper's abstract graphic (04 §5): 0 neutral, 1 leak, 2 fail, 3-5 chart palette. */
const EDGE = ["var(--line-2)", "var(--leak)", "var(--fail)", "#257de0", "#f47230", "#f2a600"] as const;

/** One of the six /illusion cards. The caller keeps one `open` at a time in presentation mode. */
export function LadderStep({
  index,
  title,
  value,
  delta,
  note,
  chart,
  open,
  tone,
  onToggle,
  valueHref,
}: {
  index: number;
  title: string;
  value: string;
  delta: string;
  note?: string;
  chart: ReactNode;
  open: boolean;
  tone: 0 | 1 | 2 | 3 | 4 | 5;
  onToggle?: () => void;
  /** Optional: makes the big value a link (evidence). A link cannot sit inside the toggle button, so the header is split. */
  valueHref?: string | null;
}) {
  const valueCls = "num text-[28px] font-semibold text-ink md:text-[32px]";
  return (
    <article
      data-testid={`ladder-${index}`}
      className="rounded-card border border-line border-l-4 bg-panel shadow-(--shadow-card)"
      style={{ borderLeftColor: EDGE[tone] }}
    >
      {valueHref ? (
        <div className="flex min-h-[44px] items-center gap-4 p-4">
          <button type="button" aria-expanded={open} onClick={onToggle} className="flex min-h-[44px] flex-1 cursor-pointer items-center gap-4 text-left">
            <span className="num text-[12.5px] font-semibold text-ink-3">{index + 1}</span>
            <span className="flex-1 text-base font-semibold tracking-[-0.01em] text-ink">{title}</span>
          </button>
          <Link href={valueHref} data-testid={`ladder-value-${index}`} className={`${valueCls} underline decoration-line-2 underline-offset-4`}>
            {value}
          </Link>
          <span className="num hidden text-sm text-ink-2 sm:inline">{delta}</span>
          <button type="button" tabIndex={-1} aria-hidden="true" onClick={onToggle} className="cursor-pointer">
            <ChevronDown size={18} aria-hidden="true" className={`transition-transform ${open ? "rotate-180" : ""}`} />
          </button>
        </div>
      ) : (
        <button type="button" aria-expanded={open} onClick={onToggle} className="flex min-h-[44px] w-full cursor-pointer items-center gap-4 p-4 text-left">
          <span className="num text-[12.5px] font-semibold text-ink-3">{index + 1}</span>
          <span className="flex-1 text-base font-semibold tracking-[-0.01em] text-ink">{title}</span>
          <span className={valueCls}>{value}</span>
          <span className="num hidden text-sm text-ink-2 sm:inline">{delta}</span>
          <ChevronDown size={18} aria-hidden="true" className={`transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      )}
      {open && (
        <div className="border-t border-line p-4">
          <p className="num m-0 mb-2 text-sm text-ink-2 sm:hidden">{delta}</p>
          {note && <p className="m-0 mb-3 text-sm text-ink-2">{note}</p>}
          {chart}
        </div>
      )}
    </article>
  );
}
