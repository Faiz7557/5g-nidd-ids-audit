"use client";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

type Bi = { id: string; en: string };
/** Shape of GET /audit/findings items (05 §6). metric.unit "pct" means the value is already in percent units. */
export interface Finding {
  id: string;
  title: Bi;
  found: Bi;
  breaks: Bi;
  did: Bi;
  metric: { label: Bi; value: number; unit: "rows" | "pct" | "flows" | "score" };
  gate: string | null;
  run_key: string | null;
  source_path: string;
}

/** 04 §5: Found → What breaks → What we did, big key number, link to the log. */
export function FindingCard({ finding: f, logHref }: { finding: Finding; logHref?: string }) {
  const { lang } = useLang();
  const v =
    f.metric.unit === "pct"
      ? `${fmt(f.metric.value, { digits: 2, lang })}%`
      : f.metric.unit === "score"
        ? fmt(f.metric.value, { digits: 4, lang })
        : fmt(f.metric.value, { digits: 0, lang });
  const blocks: [string, string][] = [
    [t("Found", "Ditemukan"), f.found[lang]],
    [t("What breaks", "Yang rusak"), f.breaks[lang]],
    [t("What we did", "Yang kami lakukan"), f.did[lang]],
  ];
  return (
    <article data-testid={`finding-${f.id}`} className="flex flex-col gap-3 rounded-card border border-line bg-panel p-4 shadow-(--shadow-card)">
      <header className="flex items-baseline gap-2">
        <span className="num text-[12.5px] font-semibold text-ink-3">{f.id}</span>
        <h3 className="m-0 text-base font-semibold tracking-[-0.01em] text-ink">{f.title[lang]}</h3>
      </header>
      <p className="m-0 flex flex-col">
        <span className="num text-[28px] font-semibold leading-tight text-ink md:text-[32px]">{v}</span>
        <span className="text-[12.5px] text-ink-3">{f.metric.label[lang]}</span>
      </p>
      <dl className="m-0 flex flex-col gap-2">
        {blocks.map(([k, body]) => (
          <div key={k}>
            <dt className="text-[12.5px] font-semibold text-ink-3">{k}</dt>
            <dd className="m-0 text-sm text-ink-2">{body}</dd>
          </div>
        ))}
      </dl>
      {logHref && (
        <a href={logHref} className="inline-flex min-h-[44px] items-center text-[12.5px] font-semibold text-ink underline md:min-h-0">
          {t("Open log", "Buka log")}
        </a>
      )}
    </article>
  );
}
