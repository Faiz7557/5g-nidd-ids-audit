"use client";
import Link from "next/link";
import { SourceTag, type SourceKind } from "./source-tag";

/** 04 §5: one big number, one line of meaning, optional origin tag. The whole card links when `href` is set. */
export function StatTile({
  label,
  value,
  meaning,
  tag,
  href,
}: {
  label: string;
  value: string;
  meaning: string;
  tag?: Extract<SourceKind, "estimate" | "demo">;
  href?: string;
}) {
  const body = (
    <>
      <span className="flex items-center justify-between gap-2 text-[12.5px] font-medium text-ink-3">
        {label}
        {tag && <SourceTag kind={tag} />}
      </span>
      <span className="num whitespace-nowrap text-[28px] font-semibold leading-tight tracking-tight text-ink md:text-[clamp(22px,2.1vw,32px)]">
        {value}
      </span>
      <span className="text-[12.5px] text-ink-2">{meaning}</span>
    </>
  );
  const cls = "flex flex-col gap-1 rounded-card border border-line bg-panel p-4 shadow-(--shadow-card)";
  return href ? (
    <Link href={href} data-testid="kpi" className={`${cls} no-underline hover:border-line-2`}>
      {body}
    </Link>
  ) : (
    <div data-testid="kpi" className={cls}>
      {body}
    </div>
  );
}
