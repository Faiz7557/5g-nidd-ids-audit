"use client";
import Link from "next/link";
import { ConfusionGrid } from "@/components/confusion-grid";
import { SidebarControls } from "@/components/sidebar-context";
import { Skeleton } from "@/components/skeleton";
import { StatTile } from "@/components/stat-tile";
import { WordReveal } from "@/components/word-reveal";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

type Num = number | null;
export interface RunData {
  run: {
    key: string;
    config_key: string;
    data: string;
    feat: string;
    scen: string;
    rep: number;
    model: string;
    target: string;
    n_train: Num;
    n_test: Num;
    fit_s: Num;
    pred_us_per_row: Num;
    macro_f1: Num;
    flow_macro_f1: Num;
    fpr: Num;
    flow_fpr: Num;
  };
  classes: { cls: string; n: Num; rec: Num; prec: Num; det: Num; flow_rec: Num }[];
  confusion: { labels: string[]; cm: number[][] } | null;
  synflood: { state: string; sttl: Num; pred: string; n: number }[] | null;
  tuned_params: Record<string, unknown> | null;
  summary: { runs: number; macro_f1: Num; macro_f1_std: Num; flow_macro_f1: Num; flow_fpr: Num; fpr: Num };
  seeds: { rep: number; run_key: string; macro_f1: Num; flow_macro_f1: Num }[];
}

const card = "rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5";
const h2 = "m-0 mb-3 text-lg font-semibold";

/** 03 §3.5 E-D. */
export function RunView({ data, runKey, row }: { data: RunData | null; runKey: string; row?: string }) {
  const { lang } = useLang();
  const title = runKey.split("|").join(" · ");
  if (!data)
    return (
      <div className="flex flex-col gap-4">
        <WordReveal as="h1" text={title} />
        <Skeleton shape="tile" />
        <Skeleton shape="chart" />
      </div>
    );
  const { run, classes, confusion, synflood, tuned_params, summary, seeds } = data;
  const f4 = (n: Num) => fmt(n, { digits: 4, lang });
  const hi = confusion && row ? confusion.labels.indexOf(row) : -1;
  const alarms = (summary.flow_fpr ?? summary.fpr ?? 0) * 1000;
  return (
    <div className="flex flex-col gap-8">
      <SidebarControls title={t("On this page", "Di halaman ini")} summary={run.config_key}>
        <nav aria-label={t("Sections", "Bagian")} className="flex flex-col gap-0.5 text-[12.5px]">
          <Link href="/evidence" className="mb-1 flex min-h-[44px] items-center rounded-ctl border border-line bg-panel px-2.5 font-semibold text-ink no-underline hover:border-line-2 lg:min-h-7">
            ← {t("All experiments", "Semua eksperimen")}
          </Link>
          {[
            ...(seeds.length > 1 ? [["#seeds", t("Score per seed", "Skor per seed")]] : []),
            ...(confusion ? [["#confusion", t("Confusion matrix", "Matriks kebingungan")]] : []),
            ["#classes", t("Per class metrics", "Metrik per kelas")],
            ...(synflood ? [["#synflood", t("SYN Flood & TTL", "SYN Flood & TTL")]] : []),
            ...(tuned_params ? [["#params", t("Tuning parameters", "Parameter tuning")]] : []),
          ].map(([href, label]) => (
            <a key={href} href={href} className="flex min-h-[44px] items-center rounded-ctl px-2 text-ink-2 no-underline transition-colors hover:bg-panel hover:text-ink lg:min-h-7">
              {label}
            </a>
          ))}
        </nav>
      </SidebarControls>
      <div className="flex flex-col gap-2">
        <Link href="/evidence" className="text-sm">
          {t("Back to evidence", "Kembali ke bukti")}
        </Link>
        <WordReveal as="h1" text={title} />
        <p className="num m-0 text-sm text-ink-2">
          {t("Data", "Data")} {run.data} · {t("features", "fitur")} {run.feat} · {t("scenario", "skenario")} {run.scen} · {run.model} · {run.target} · {t("seed", "seed")} {run.rep}
        </p>
      </div>

      <section aria-label={t("KPI", "KPI")} className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label={t("Macro-F1", "Macro-F1")}
          value={f4(summary.macro_f1)}
          meaning={`± ${f4(summary.macro_f1_std)} · ${fmt(summary.runs, { digits: 0, lang })} ${t("runs", "run")}`}
        />
        <StatTile label={t("Macro-F1 per flow", "Macro-F1 per flow")} value={f4(summary.flow_macro_f1)} meaning={t("Each flow counted once.", "Tiap flow dihitung sekali.")} />
        <StatTile label={t("False alarms per 1,000 normal flows", "Alarm palsu per 1.000 flow normal")} value={fmt(alarms, { digits: 2, lang })} meaning={t("Mean over seeds.", "Rata-rata antar seed.")} />
        <StatTile
          label={t("Train / predict time", "Waktu latih / prediksi")}
          value={`${fmt(run.fit_s, { digits: 1, lang })} s`}
          meaning={`${fmt(run.pred_us_per_row, { digits: 1, lang })} µs ${t("per row", "per baris")}`}
        />
      </section>

      {seeds.length > 1 && (
        <section id="seeds" className={card}>
          <h2 className={h2}>{t("Score per seed", "Skor per seed")}</h2>
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {seeds.map((s) => (
              <li key={s.run_key} data-testid="seed" className="num flex flex-wrap gap-x-4 text-sm text-ink-2">
                <Link href={`/evidence/${encodeURIComponent(s.run_key)}`}>seed {s.rep}</Link>
                <span>Macro-F1 {f4(s.macro_f1)}</span>
                <span>{t("per flow", "per flow")} {f4(s.flow_macro_f1)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {confusion && (
        <section id="confusion" data-tour="cm" className={card}>
          <h2 className={h2}>{t("Confusion matrix", "Matriks kebingungan")}</h2>
          <ConfusionGrid labels={confusion.labels} cm={confusion.cm} highlightRow={hi >= 0 ? hi : undefined} />
        </section>
      )}

      <section id="classes" className={card}>
        <h2 className={h2}>{t("Recall and precision per class", "Recall dan presisi per kelas")}</h2>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="text-[12.5px] text-ink-3">
                <th scope="col" className="py-1 pr-3 font-semibold">{t("Class", "Kelas")}</th>
                <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("Rows", "Baris")}</th>
                <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("Recall", "Recall")}</th>
                <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("Precision", "Presisi")}</th>
                <th scope="col" className="py-1 pr-3 text-right font-semibold">{t("Recall per flow", "Recall per flow")}</th>
              </tr>
            </thead>
            <tbody>
              {classes.map((c) => (
                <tr key={c.cls} aria-current={c.cls === row ? "true" : undefined} className={`border-t border-line ${c.cls === row ? "bg-panel-2 font-bold" : ""}`}>
                  <th scope="row" className="py-2 pr-3 text-left">{c.cls}</th>
                  <td className="num py-2 pr-3 text-right">{fmt(c.n, { digits: 0, lang })}</td>
                  <td className="num py-2 pr-3 text-right">{fmt(c.rec, { pct: true, lang })}</td>
                  <td className="num py-2 pr-3 text-right">{fmt(c.prec, { pct: true, lang })}</td>
                  <td className="num py-2 pr-3 text-right">{fmt(c.flow_rec, { pct: true, lang })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {synflood && (
        <section id="synflood" className={card}>
          <h2 className={h2}>{t("SYN Flood by State and TTL", "SYN Flood menurut State dan TTL")}</h2>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="text-[12.5px] text-ink-3">
                  <th scope="col" className="py-1 pr-3 font-semibold">{t("State", "State")}</th>
                  <th scope="col" className="py-1 pr-3 text-right font-semibold">sTtl</th>
                  <th scope="col" className="py-1 pr-3 font-semibold">{t("Predicted as", "Ditebak sebagai")}</th>
                  <th scope="col" className="py-1 text-right font-semibold">{t("Rows", "Baris")}</th>
                </tr>
              </thead>
              <tbody>
                {synflood.map((s, i) => (
                  <tr key={i} className="border-t border-line">
                    <td className="py-2 pr-3">{s.state}</td>
                    <td className="num py-2 pr-3 text-right">{fmt(s.sttl, { digits: 0, lang })}</td>
                    <td className="py-2 pr-3">{s.pred}</td>
                    <td className="num py-2 text-right">{fmt(s.n, { digits: 0, lang })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {tuned_params && (
        <section id="params" className={card}>
          <h2 className={h2}>{t("Tuning parameters", "Parameter tuning")}</h2>
          <p className="m-0 mb-2 text-sm text-ink-2">
            {t("Chosen once, on seed 0 and fold 0.", "Dipilih sekali, pada seed 0 dan fold 0.")}
          </p>
          <dl className="num m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            {Object.entries(tuned_params).map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-ink-3">{k}</dt>
                <dd className="m-0">{String(v)}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}
