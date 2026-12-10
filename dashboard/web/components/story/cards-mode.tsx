"use client";
// Card mode: the accessible fallback of the story (LadderStep, one open at a time, Back/Next, arrow keys).
import { useEffect, useState } from "react";
import Link from "next/link";
import { BarChart } from "@/components/charts/bar";
import { DotChart } from "@/components/charts/dot";
import { SlopeChart } from "@/components/charts/slope";
import { LadderStep } from "@/components/ladder-step";
import { Pill } from "@/components/pill";
import { SourceTag } from "@/components/source-tag";
import { StatusChip } from "@/components/status-chip";
import { WordReveal } from "@/components/word-reveal";
import { fmt, type Lang } from "@/lib/format";
import { t } from "@/lib/i18n";
import { chartSpec, evidenceHref, stepOf, stepSummary, type ChartSpec, type IllusionData, type StoryModel } from "./story-data";

function Chart({ spec }: { spec: ChartSpec }) {
  if (spec.kind === "bar") return <BarChart ariaLabel={spec.aria} categories={spec.categories} values={spec.values} unit="pct" height={150} />;
  if (spec.kind === "dot") return <DotChart ariaLabel={spec.aria} categories={spec.categories} seeds={spec.seeds} unit="score" height={200} />;
  if (spec.kind === "seeds")
    return (
      <div className="grid gap-3 md:grid-cols-2">
        <SlopeChart ariaLabel={spec.aria} labels={spec.slope.labels} series={spec.slope.series} unit="score" height={240} />
        <DotChart ariaLabel={spec.dot.aria} categories={spec.dot.categories} seeds={spec.dot.seeds} mean={spec.dot.mean} unit="score" height={240} />
      </div>
    );
  // pair: both sides of the TTL trade, side by side (04 §7)
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <div>
        <p className="m-0 mb-1 text-[12.5px] font-medium text-ink-3">{t("SYN Flood caught", "SYN Flood tertangkap")}</p>
        <BarChart ariaLabel={spec.aria} categories={spec.categories} values={spec.values} unit="pct" height={110} />
      </div>
      <div>
        <p className="m-0 mb-1 text-[12.5px] font-medium text-ink-3">{t("False alarms per hour", "Alarm palsu per jam")}</p>
        <ul className="m-0 list-none p-0">
          {spec.alarms.map((a) => (
            <li key={a.label} className="flex justify-between border-b border-line py-2 text-sm">
              <span>{a.label}</span>
              <span className="num font-semibold">{a.value}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export function CardsMode({ illusion, model: M, lang }: { illusion: IllusionData; model: StoryModel; lang: Lang }) {
  const [open, setOpen] = useState(0);
  const last = illusion.steps.length - 1;
  const go = (d: number) => setOpen((o) => Math.min(last, Math.max(0, o + d)));

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable)) return;
      if (e.key === "ArrowRight") setOpen((o) => Math.min(last, o + 1));
      else if (e.key === "ArrowLeft") setOpen((o) => Math.max(0, o - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [last]);

  const headline = M.h2.flat().map((s) => s.s).filter(Boolean).join(" ");
  const pct0 = fmt(stepOf(illusion, "reported").after.value, { pct: true, digits: 0, lang });
  const btn = "inline-flex h-[44px] min-w-24 cursor-pointer items-center justify-center rounded-ctl border border-line-2 px-4 text-[12.5px] font-semibold text-ink disabled:cursor-default disabled:opacity-40 md:h-8";

  return (
    <div data-testid="story-cards" className="mx-auto flex w-full max-w-[1200px] flex-col gap-4 px-[var(--gut)] pb-12 pt-4">
      <WordReveal as="h1" text={t(`The ${pct0} illusion`, `Ilusi ${pct0}`)} />
      <p className="m-0 text-[20px] font-medium tracking-[-0.02em] text-ink">{headline}</p>
      <div className="flex items-center justify-between gap-3" role="group" aria-label={t("Step controls", "Kontrol langkah")}>
        <span className="num text-[12.5px] text-ink-3">
          {open + 1} / {illusion.steps.length}
        </span>
        <div className="flex gap-2">
          <button type="button" className={btn} onClick={() => go(-1)} disabled={open === 0}>
            {t("Back", "Kembali")}
          </button>
          <button type="button" className={btn} onClick={() => go(1)} disabled={open === last}>
            {t("Next", "Lanjut")}
          </button>
        </div>
      </div>
      <div data-tour="ladder" className="flex flex-col gap-3">
        {illusion.steps.map((s, i) => {
          const sum = stepSummary(s, lang);
          const spec = chartSpec(s, lang);
          const href = evidenceHref(s.after.run_key);
          return (
            <div key={s.id} id={s.id} className="scroll-mt-20">
              <LadderStep
                index={i}
                title={s.title[lang]}
                value={sum.value}
                delta={sum.delta}
                note={s.note?.[lang]}
                tone={Math.min(5, i) as 0 | 1 | 2 | 3 | 4 | 5}
                open={open === i}
                valueHref={href}
                onToggle={() => setOpen(open === i ? -1 : i)}
                chart={
                  <div className="flex flex-col gap-3">
                    {s.source === "reference" ? (
                      <p className="m-0 flex flex-wrap items-center gap-2 text-sm text-ink-2">
                        <SourceTag kind="reference" />
                        {t("Original paper (Samarakoon et al., 2022a)", "Paper asli (Samarakoon dkk., 2022a)")}
                      </p>
                    ) : null}
                    {spec && <Chart spec={spec} />}
                    {href && (
                      <Link href={href} data-testid={`evidence-${s.id}`} data-tour={i === 0 ? "evidence-link" : undefined}className="w-fit text-sm font-semibold text-ink underline underline-offset-4">
                        {t("See evidence", "Lihat bukti")}: <span className="num">{sum.value}</span>
                      </Link>
                    )}
                  </div>
                }
              />
            </div>
          );
        })}
      </div>

      <section aria-label={t("Verdict", "Vonis")} data-testid="story-verdict" data-tour="verdicts"className="rounded-card border border-line bg-panel p-4 shadow-(--shadow-card)">
        <p className="m-0 mb-3 text-[18px] font-medium tracking-[-0.02em]">{M.verdictHead.map((s) => s.s).join(" ")}</p>
        <div className="grid gap-3 sm:grid-cols-3">
          {M.notes.map((n) => (
            <div key={n.status} className="flex flex-col gap-1">
              <StatusChip status={n.status} size="lg" />
              <span className="num text-[32px] font-semibold leading-none">{n.count}</span>
              <span className="text-[12.5px] text-ink-3">{n.sub}</span>
            </div>
          ))}
        </div>
      </section>

      <section aria-label={M.recsHead} data-testid="story-recs" className="rounded-card border border-line bg-panel p-4 shadow-(--shadow-card)">
        <p className="m-0 mb-2 text-[18px] font-medium tracking-[-0.02em]">{M.recsHead}</p>
        <ol className="m-0 mb-4 pl-5 text-sm text-ink-2">
          {M.recs.map((r) => (
            <li key={r} className="py-0.5">
              {r}
            </li>
          ))}
        </ol>
        <div className="flex flex-wrap gap-2">
          {M.recsCta.href && <Pill href={M.recsCta.href}>{M.recsCta.label}</Pill>}
          {M.recsSecondaryCta.href && (
            <Pill href={M.recsSecondaryCta.href} variant="ghost">
              {M.recsSecondaryCta.label}
            </Pill>
          )}
        </div>
      </section>
    </div>
  );
}
