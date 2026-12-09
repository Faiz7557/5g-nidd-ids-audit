"use client";
import { StatusChip, STATUS_META, TONE_CLASS } from "./status-chip";

/** 04 §5: 4 px status line on the left, chip lg, 20 px headline. */
export function VerdictBanner({ verdict, headline }: { verdict: "ready" | "validate" | "not_ready"; headline: string }) {
  const tone = TONE_CLASS[STATUS_META[verdict].tone];
  return (
    <section
      data-testid="verdict"
      className={`flex flex-col gap-3 rounded-card border border-line border-l-4 bg-panel p-4 shadow-(--shadow-card) md:flex-row md:items-center md:gap-5 md:p-5 ${tone.edge}`}
    >
      <StatusChip status={verdict} size="lg" />
      <p className="m-0 text-lg font-medium tracking-[-0.02em] text-ink md:text-xl">{headline}</p>
    </section>
  );
}
