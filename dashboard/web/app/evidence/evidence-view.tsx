"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { SidebarControls } from "@/components/sidebar-context";
import { Skeleton } from "@/components/skeleton";
import { StatusChip, type Status } from "@/components/status-chip";
import { WordReveal } from "@/components/word-reveal";
import { cfg, PARITY_16 } from "@/lib/cfg";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

export interface RunSummary {
  config_key: string;
  data: string;
  feat: string;
  scen: string;
  model: string;
  target: string;
  runs: number;
  rep0_key: string;
  macro_f1: number | null;
  macro_f1_std: number | null;
  flow_macro_f1: number | null;
  fpr: number | null;
  flow_fpr: number | null;
  det_rate: number | null;
  source: "paper" | "zoo";
  min_det: { cls: string; det: number } | null;
}
interface Assessment {
  verdict: Status;
  kpis: { false_alarms_per_hour_flow: number | null };
  gates: { id: string; status: Status }[];
  classes: { cls: string; det: number; status: string }[];
}
export interface EvidenceData {
  configs: RunSummary[];
  readiness: { items: { cross_key: string; available: boolean; assessment: Assessment | null }[] };
  meta: { counts: { runs: number; configs: number; zoo_runs: number; zoo_configs: number } };
}

/** Filter chips of E-B: query key -> allowed values. */
const FILTERS: Record<string, string[]> = {
  exp: ["E1", "E3", "E4", "E5", "E8", "E10"],
  data: ["A", "B", "C", "S1", "S2"],
  feat: ["F0", "Seq", "Offset", "F1", "F2", "F3", "Fsrc", "Fdst"],
  scen: ["P1", "P2pola", "P2flow", "P3a", "P3b"],
  model: ["dt", "rf", "xgb", "majority", "cat", "ens", "lr", "svm", "mlp", "cnn1d", "cnn2d", "resnet", "tabnet", "dcnv2", "realmlp", "random"],
  target: ["9c", "bin"],
};
const FILTER_NAME: Record<string, [string, string]> = {
  exp: ["Experiment", "Eksperimen"],
  data: ["Data", "Data"],
  feat: ["Features", "Fitur"],
  scen: ["Scenario", "Skenario"],
  model: ["Model", "Model"],
  target: ["Target", "Target"],
};
const SOURCES: [string, string, string][] = [
  ["paper", "Paper", "Paper"],
  ["zoo", "Model zoo", "Model zoo"],
  ["all", "All", "Semua"],
];
const card = "rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5";
const href = (k: string) => `/evidence/${encodeURIComponent(k)}`;

type SortKey = "macro_f1" | "flow_macro_f1" | "alarms" | "det_rate" | "runs";
const alarms = (r: RunSummary) => (r.flow_fpr ?? r.fpr ?? 0) * 1000; // per 1,000 normal flows

/** 03 §3.5, E-A to E-E. */
export function EvidenceView({ data, active }: { data: EvidenceData | null; active: Record<string, string> }) {
  const { lang } = useLang();
  const router = useRouter();
  const [sort, setSort] = useState<{ k: SortKey; desc: boolean } | null>(null);
  const n = data ? `${fmt(data.meta.counts.runs, { digits: 0, lang })}` : "";
  const c = data ? `${fmt(data.meta.counts.configs, { digits: 0, lang })}` : "";
  const title = data
    ? t(
        `${n} runs, ${c} configurations. The top lab score does not guarantee the top score at a new site.`,
        `${n} run, ${c} konfigurasi. Skor tertinggi di lab tidak menjamin skor tertinggi di BS baru.`,
      )
    : t("Evidence behind every number.", "Bukti di balik setiap angka.");
  if (!data)
    return (
      <div className="flex flex-col gap-4">
        <WordReveal as="h1" text={title} />
        <Skeleton shape="chart" />
      </div>
    );

  const val = (r: RunSummary, k: SortKey) => (k === "alarms" ? alarms(r) : k === "runs" ? r.runs : (r[k] ?? -1));
  const rows = sort ? [...data.configs].sort((a, b) => (val(a, sort.k) - val(b, sort.k)) * (sort.desc ? -1 : 1)) : data.configs;
  const q = (k: string, v: string | null) => {
    const p = new URLSearchParams(active);
    if (v === null) p.delete(k);
    else p.set(k, v);
    return `/evidence${p.size ? `?${p}` : ""}`;
  };
  const th = (k: SortKey, label: string) => (
    <th scope="col" aria-sort={sort?.k === k ? (sort.desc ? "descending" : "ascending") : undefined} className="py-1 pr-3 text-right font-semibold">
      <button type="button" className="font-semibold" onClick={() => setSort({ k, desc: sort?.k === k ? !sort.desc : true })}>
        {label}
      </button>
    </th>
  );
  const pm = (r: RunSummary) => `${fmt(r.macro_f1, { digits: 4, lang })} ± ${fmt(r.macro_f1_std, { digits: 4, lang })}`;

  // E-E: the 16 configurations of Table 5.1, from /readiness/all.
  const byKey = new Map(data.readiness.items.map((i) => [i.cross_key, i]));
  const verdicts = PARITY_16.map(([model, feat, d, bs]) => {
    const c = { model, feat, data: d, train_bs: bs, target: "9c" as const };
    return { c, a: byKey.get(cfg.key(c))?.assessment ?? null };
  });
  const gateChips = (a: Assessment) =>
    a.gates.map((g) => (
      <StatusChip key={g.id} status={g.status} size="sm" label={`${g.id} ${g.status === "na" ? "N/A" : ""}`.trim()} />
    ));
  const lowest = (a: Assessment) => a.classes.filter((c) => c.status !== "insufficient").sort((x, y) => x.det - y.det)[0];

  const activeEntries = Object.entries(active).filter(([, v]) => Boolean(v));
  const filterSummary = activeEntries.length
    ? activeEntries.map(([k, v]) => `${k}:${v}`).join(" · ")
    : t("Paper runs", "Run paper");

  return (
    <div className="flex flex-col gap-8">
      <SidebarControls title={t("Filter experiments", "Filter eksperimen")} summary={filterSummary}>
        <div data-tour="filters" aria-label={t("Filters", "Filter")} className="flex flex-col gap-3">
          {activeEntries.length > 0 && (
            <div className="flex items-center justify-between gap-2 text-[11.5px]">
              <span className="text-ink-3">
                {activeEntries.length} {t("active", "aktif")}
              </span>
              <Link href="/evidence" className="font-semibold text-signal no-underline hover:underline">
                {t("Reset", "Reset")}
              </Link>
            </div>
          )}
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Source", "Sumber")}</span>
            <div className="flex flex-wrap gap-1">
              {SOURCES.map(([v, en, id]) => {
                const on = (active.source ?? "paper") === v;
                return (
                  <Link
                    key={v}
                    href={q("source", v === "paper" ? null : v)}
                    aria-current={on ? "true" : undefined}
                    className={`inline-flex min-h-[44px] items-center rounded-ctl border px-2.5 text-[12px] no-underline transition-colors lg:min-h-7 ${
                      on ? "border-ink bg-ink font-semibold text-ground" : "border-line bg-panel text-ink-2 hover:border-line-2 hover:text-ink"
                    }`}
                  >
                    {t(en, id)}
                  </Link>
                );
              })}
            </div>
          </div>
          {Object.entries(FILTERS).map(([k, opts]) => {
            const label = FILTER_NAME[k][lang === "en" ? 0 : 1];
            const chips = (
              <div className="flex flex-wrap gap-1">
                {opts.map((o) => {
                  const on = active[k] === o;
                  return (
                    <Link
                      key={o}
                      href={q(k, on ? null : o)}
                      aria-current={on ? "true" : undefined}
                      className={`inline-flex min-h-[44px] items-center rounded-ctl border px-2 text-[11.5px] no-underline transition-colors lg:min-h-7 ${
                        on ? "border-ink bg-ink font-semibold text-ground" : "border-line bg-panel text-ink-2 hover:border-line-2 hover:text-ink"
                      }`}
                    >
                      {o}
                    </Link>
                  );
                })}
              </div>
            );
            if (k === "model") {
              return (
                <details key={k} open={Boolean(active.model)} className="group">
                  <summary className="cursor-pointer list-none py-1 text-[11.5px] font-medium text-ink-3 hover:text-ink">
                    {label} {active.model ? `(${active.model})` : `(${opts.length})`} ▾
                  </summary>
                  <div className="pt-1">{chips}</div>
                </details>
              );
            }
            return (
              <div key={k} className="flex flex-col gap-1">
                <span className="text-[11.5px] font-medium text-ink-3">{label}</span>
                {chips}
              </div>
            );
          })}
        </div>
      </SidebarControls>

      <WordReveal as="h1" text={title} />

      <section id="configs" data-tour="table" aria-label={t("Configurations", "Konfigurasi")} className={card}>
        <p className="m-0 mb-3 text-sm text-ink-2" data-testid="cfg-count">
          {fmt(rows.length, { digits: 0, lang })} {t("configurations shown", "konfigurasi tampil")}
        </p>
        {rows.length === 0 ? (
          <p className="m-0 text-sm text-ink-2">
            {t("No configuration matches these filters. ", "Tidak ada konfigurasi yang cocok dengan filter ini. ")}
            <Link href="/evidence">{t("Reset filters", "Reset filter")}</Link>
          </p>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="text-[12.5px] text-ink-3">
                    <th scope="col" className="py-1 pr-3 font-semibold">{t("Configuration", "Konfigurasi")}</th>
                    {th("macro_f1", t("Macro-F1 mean ± std", "Macro-F1 rata-rata ± std"))}
                    {th("flow_macro_f1", t("Macro-F1 per flow", "Macro-F1 per flow"))}
                    {th("alarms", t("False alarms per 1,000 normal flows", "Alarm palsu per 1.000 flow normal"))}
                    {th("det_rate", t("Detection rate", "Tingkat deteksi"))}
                    <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("Lowest detection", "Deteksi terendah")}</th>
                    {th("runs", t("Runs", "Run"))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr
                      key={r.config_key}
                      data-testid="cfg-row"
                      onClick={() => router.push(href(r.rep0_key))}
                      className="cursor-pointer border-t border-line align-top hover:bg-panel-2"
                    >
                      <th scope="row" className="num py-2 pr-3 font-semibold text-ink">
                        <Link href={href(r.rep0_key)} onClick={(e) => e.stopPropagation()}>
                          {r.config_key}
                        </Link>
                      </th>
                      <td className="num py-2 pr-3 text-right">{pm(r)}</td>
                      <td className="num py-2 pr-3 text-right">{fmt(r.flow_macro_f1, { digits: 4, lang })}</td>
                      <td className="num py-2 pr-3 text-right">{fmt(alarms(r), { digits: 2, lang })}</td>
                      <td className="num py-2 pr-3 text-right">{fmt(r.det_rate, { pct: true, digits: 2, lang })}</td>
                      <td className="num py-2 pr-3 text-right" data-testid="min-det">{r.min_det ? `${r.min_det.cls} ${fmt(r.min_det.det, { pct: true, digits: 1, lang })}` : "–"}</td>
                      <td className="num py-2 text-right">{fmt(r.runs, { digits: 0, lang })}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <ul className="m-0 flex list-none flex-col gap-3 p-0 md:hidden">
              {rows.map((r) => (
                <li key={r.config_key} data-testid="cfg-row" className="rounded-ctl border border-line p-3">
                  <Link href={href(r.rep0_key)} className="num block min-h-11 break-all text-sm font-semibold">
                    {r.config_key}
                  </Link>
                  <dl className="m-0 mt-1 grid grid-cols-2 gap-x-3 gap-y-1 text-[12.5px] text-ink-2">
                    <dt>{t("Macro-F1", "Macro-F1")}</dt>
                    <dd className="num m-0 text-right">{pm(r)}</dd>
                    <dt>{t("Per flow", "Per flow")}</dt>
                    <dd className="num m-0 text-right">{fmt(r.flow_macro_f1, { digits: 4, lang })}</dd>
                    <dt>{t("Alarms / 1,000 normal", "Alarm / 1.000 normal")}</dt>
                    <dd className="num m-0 text-right">{fmt(alarms(r), { digits: 2, lang })}</dd>
                    <dt>{t("Detection rate", "Tingkat deteksi")}</dt>
                    <dd className="num m-0 text-right">{fmt(r.det_rate, { pct: true, digits: 2, lang })}</dd>
                    <dt>{t("Lowest detection", "Deteksi terendah")}</dt>
                    <dd className="num m-0 text-right" data-testid="min-det">{r.min_det ? `${r.min_det.cls} ${fmt(r.min_det.det, { pct: true, digits: 1, lang })}` : "–"}</dd>
                    <dt>{t("Runs", "Run")}</dt>
                    <dd className="num m-0 text-right">{fmt(r.runs, { digits: 0, lang })}</dd>
                  </dl>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>

      <section id="verdicts" className={`${card} scroll-mt-24`}>
        <h2 className="m-0 mb-1 text-lg font-semibold">{t("Verdicts of the paper table", "Vonis tabel paper")}</h2>
        <p className="m-0 mb-3 text-sm text-ink-2">{t("This table matches Table 5.1 of the paper.", "Tabel ini sama dengan Tabel 5.1 paper.")}</p>
        <div className="hidden overflow-x-auto md:block">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="text-[12.5px] text-ink-3">
                <th scope="col" className="py-1 pr-3 font-semibold">{t("Model, features, data", "Model, fitur, data")}</th>
                <th scope="col" className="py-1 pr-3 font-semibold">{t("Direction", "Arah")}</th>
                <th scope="col" className="py-1 pr-3 font-semibold">{t("Gates", "Gate")}</th>
                <th scope="col" className="py-1 pr-3 font-semibold">{t("Lowest detection", "Deteksi terendah")}</th>
                <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("False alarms / hour", "Alarm palsu / jam")}</th>
                <th scope="col" className="py-1 font-semibold">{t("Verdict", "Vonis")}</th>
              </tr>
            </thead>
            <tbody>
              {verdicts.map(({ c, a }) => (
                <tr key={cfg.key(c)} data-testid="verdict-row" className="border-t border-line align-top">
                  <th scope="row" className="num py-2 pr-3 font-semibold text-ink">
                    {c.model.toUpperCase()} {c.feat} {c.data}
                  </th>
                  <td className="num py-2 pr-3">BS{c.train_bs} → BS{c.train_bs === 1 ? 2 : 1}</td>
                  <td className="py-2 pr-3">
                    <div className="flex flex-wrap gap-1">{a && gateChips(a)}</div>
                  </td>
                  <td className="num py-2 pr-3">{a && lowest(a) ? `${lowest(a).cls} ${fmt(lowest(a).det, { digits: 4, lang })}` : "–"}</td>
                  <td className="num py-2 pr-3 text-right">{fmt(a?.kpis.false_alarms_per_hour_flow ?? null, { digits: 1, lang })}</td>
                  <td className="py-2">{a && <StatusChip status={a.verdict} size="sm" />}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ul className="m-0 flex list-none flex-col gap-3 p-0 md:hidden">
          {verdicts.map(({ c, a }) => (
            <li key={cfg.key(c)} data-testid="verdict-row" className="flex flex-col gap-2 rounded-ctl border border-line p-3">
              <strong className="num text-sm">
                {c.model.toUpperCase()} {c.feat} {c.data} · BS{c.train_bs} → BS{c.train_bs === 1 ? 2 : 1}
              </strong>
              <div className="flex flex-wrap gap-1">{a && gateChips(a)}</div>
              <span className="num text-[12.5px] text-ink-2">
                {a && lowest(a) ? `${lowest(a).cls} ${fmt(lowest(a).det, { digits: 4, lang })}` : "–"} · {fmt(a?.kpis.false_alarms_per_hour_flow ?? null, { digits: 1, lang })} {t("alarms/h", "alarm/jam")}
              </span>
              {a && <StatusChip status={a.verdict} size="sm" />}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
