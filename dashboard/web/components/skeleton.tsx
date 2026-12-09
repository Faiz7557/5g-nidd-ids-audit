"use client";

const SHAPE = {
  tile: "h-28 rounded-card",
  row: "h-12 rounded-ctl",
  chart: "h-64 rounded-card",
  text: "h-4 w-2/3 rounded-ctl",
} as const;

/** Placeholder that follows the shape of the section it stands in for. */
export function Skeleton({ shape }: { shape: keyof typeof SHAPE }) {
  return <div aria-hidden="true" data-testid="skeleton" className={`w-full bg-line motion-safe:animate-pulse ${SHAPE[shape]}`} />;
}
