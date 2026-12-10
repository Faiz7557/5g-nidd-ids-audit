"use client";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api, API_BASE } from "@/lib/api";
import { cfg, type Cfg } from "@/lib/cfg";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";
import { gateLabel } from "@/lib/names";
import { AttackBar } from "@/components/attack-bar";
import { GateRow } from "@/components/gate-row";
import { SegmentedControl, type SegOption } from "@/components/segmented-control";
import { SidebarControls } from "@/components/sidebar-context";
import { ShowMath } from "@/components/show-math";
import { Skeleton } from "@/components/skeleton";
import { SourceTag } from "@/components/source-tag";
import { StatTile } from "@/components/stat-tile";
import { StatusChip, type Status } from "@/components/status-chip";
import { VerdictBanner } from "@/components/verdict-banner";
import { WordReveal } from "@/components/word-reveal";
import { LAST_VERDICT_KEY } from "@/components/shell";
import { Signoff } from "./signoff";

type Bi = { id: string; en: string };
type Verdict = "ready" | "validate" | "not_ready";
interface Assessment {
  cross_key: string;
  lab_key: string;
  test_bs: number;
  verdict: Verdict;
  headline: Bi;
  kpis: {
    caught_in_10: number;
    false_alarms_per_hour_flow: number | null;
    false_alarms_per_hour_record: number | null;
    lab_macro_f1: number | null;
    cross_macro_f1: number;
    gates_passed: number;
    gates_total: number;
  };
  gates: { id: string; status: string; value: number | null; threshold: unknown; why: Bi; evidence: { finding: string | null; run_key: string | null } }[];
  classes: { cls: string; det: number; rec: number | null; flow_rec: number | null; n: number | null; missed: number | null; caught_in_10: number; status: string }[];
  reasons: { kind: string; ref: string; text: Bi }[];
  alternatives: string[];
  raw: { cross: Record<string, number | null>; lab: Record<string, number | null>; rates: { records_per_hour: number; flows_per_hour: number } | null };
}
interface Item {
  cfg: Cfg;
  cross_key: string;
  available: boolean;
  assessment: Assessment | null;
}
export interface Readiness {
  budget: number;
  items: Item[];
  counts: { ready: number; validate: number; not_ready: number };
}

const MODELS = { dt: "Decision Tree", rf: "Random Forest", xgb: "XGBoost" } as const;
const CLASS_NAME: Record<string, string> = {
  SYNFlood: "SYN Flood",
  HTTPFlood: "HTTP Flood",
  UDPFlood: "UDP Flood",
  ICMPFlood: "ICMP Flood",
  SlowrateDoS: "Slowrate DoS",
  SYNScan: "SYN Scan",
  UDPScan: "UDP Scan",
  TCPConnectScan: "TCP Connect Scan",
};
const dir = (bs: number) => `BS${bs} → BS${bs === 1 ? 2 : 1}`;

function featLabel(f: Cfg["feat"]) {
  return {
    F1: t("46 features + Seq/Offset", "46 fitur + Seq/Offset"),
    F2: t("46 features", "46 fitur"),
    F3: t("no TTL/hop", "tanpa TTL-hop"),
    Fsrc: t("source side", "sisi sumber"),
    Fdst: t("destination side", "sisi tujuan"),
  }[f];
}

const noop = () => () => {};

export function ReadinessView({ initial }: { initial: Readiness | null }) {
  const { lang } = useLang();
  const sp = useSearchParams();
  // Own state, so a click works instantly even before Next patches history; re-synced when the URL changes from outside (nav chip, back button).
  const [seen, setSeen] = useState(sp.toString());
  const [cur, setCur] = useState(() => cfg.parse(new URLSearchParams(sp.toString())));
  if (sp.toString() !== seen) {
    setSeen(sp.toString());
    setCur(cfg.parse(new URLSearchParams(sp.toString())));
  }
  const [data, setData] = useState<Readiness | null>(initial);
  const [b, setB] = useState(cur.budget);
  // true only after hydration; e2e waits for data-hydrated before timing a change (NFR-02 = warm page)
  const hydrated = useSyncExternalStore(noop, () => true, () => false);

  // Sleeping API (03 §4): retry every 5 s, at most 24 times, then the page fills in by itself.
  const asleep = data === null;
  useEffect(() => {
    if (!asleep) return;
    let tries = 0;
    const id = setInterval(async () => {
      if (++tries > 24) return clearInterval(id);
      try {
        setData(await api<Readiness>(`/readiness/all?budget=${b}`));
        clearInterval(id);
      } catch {
        /* still waking */
      }
    }, 5000);
    return () => clearInterval(id);
  }, [asleep]); // eslint-disable-line react-hooks/exhaustive-deps

  // Budget slider: 250 ms debounce, then the only refetch this page ever does.
  useEffect(() => {
    if (!data || b === data.budget) return;
    const id = setTimeout(async () => {
      try {
        const r = await api<Readiness>(`/readiness/all?budget=${b}`);
        setData(r);
        window.history.replaceState(null, "", `?${cfg.toQuery({ ...cfg.parse(new URLSearchParams(window.location.search)), budget: b })}`);
      } catch {
        /* keep the previous numbers */
      }
    }, 250);
    return () => clearTimeout(id);
  }, [b, data]);

  const byKey = useMemo(() => new Map((data?.items ?? []).map((i) => [i.cross_key, i])), [data]);
  const item = byKey.get(cfg.key(cur));
  const a = item?.assessment ?? null;

  useEffect(() => {
    if (!a) return;
    const q = cfg.toQuery({ ...cur, budget: b });
    localStorage.setItem(LAST_VERDICT_KEY, JSON.stringify({ verdict: a.verdict, model: cur.model, q }));
  }, [a, cur, b]);

  const go = (patch: Partial<Cfg>) => {
    const next = { ...cur, ...patch };
    window.history.pushState(null, "", `?${cfg.toQuery({ ...next, budget: b })}`);
    setCur({ ...next, budget: b });
  };

  /** An option is enabled when the config with only that option changed has evidence (03 §3.1 R-A). */
  const opts = <K extends keyof Cfg>(k: K, list: [Cfg[K], string][]): SegOption<string>[] =>
    list.map(([v, label]) => {
      const probe = { ...cur, [k]: v } as Cfg;
      const ok = item?.available
        ? byKey.get(cfg.key(probe))?.available
        : (data?.items ?? []).some((i) => i.available && i.cfg[k] === v);
      return { value: String(v), label, disabled: !ok, reason: t("Not tested", "Tidak dieksperimenkan") };
    });

  const title = t("Is this IDS ready for another cell site?", "Siapkah IDS ini dipasang di base station lain?");

  if (!data)
    return (
      <div className="flex flex-col gap-6">
        <WordReveal as="h1" text={title} />
        <Skeleton shape="row" />
        <Skeleton shape="row" />
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} shape="tile" />
          ))}
        </div>
        <Skeleton shape="chart" />
      </div>
    );

  const q = cfg.toQuery({ ...cur, budget: b });
  const k = a?.kpis;
  const alarm = k?.false_alarms_per_hour_flow;
  const download = () => {
    if (!a) return;
    const report = { cfg: cur, budget: b, verdict: a.verdict, headline: a.headline, gates: a.gates, kpis: k, classes: a.classes, source_runs: [a.cross_key, a.lab_key], downloaded_at: new Date().toISOString() };
    const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }));
    const el = document.createElement("a");
    el.href = url;
    el.download = `nidd-readiness-${a.cross_key.replace(/[^\w.-]+/g, "_")}.json`;
    el.click();
    URL.revokeObjectURL(url);
  };
  const ctl = "inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold md:min-h-8";
  const dataA = cur.data === "A";
  const summary = `${MODELS[cur.model]} · ${featLabel(cur.feat)} · ${dataA ? t("Original", "Asli") : t("Clean", "Bersih")} · ${dir(cur.train_bs)}`;

  return (
    <div className="flex flex-col gap-6" data-hydrated={hydrated || undefined}>
      <SidebarControls title={t("IDS Configuration", "Konfigurasi IDS")} summary={summary}>
        <div data-tour="config" aria-label={t("Configuration", "Konfigurasi")} className="flex flex-col gap-3">
          {(
            [
              [t("Model", "Model"), "model", "stack", 2, opts("model", [["dt", MODELS.dt], ["rf", MODELS.rf], ["xgb", MODELS.xgb]])],
              [
                t("Features", "Fitur"),
                "feat",
                "stack",
                2,
                opts("feat", (["F1", "F2", "F3", "Fsrc", "Fdst"] as const).map((f) => [f, featLabel(f)] as [Cfg["feat"], string])),
              ],
              [t("Data", "Data"), "data", "grid", 2, opts("data", [["A", t("Original", "Asli")], ["B", t("Clean", "Bersih")]])],
              [
                t("Direction", "Arah"),
                "train_bs",
                "stack",
                2,
                opts("train_bs", [
                  [1, t("Train BS1, test BS2", "Latih BS1, uji BS2")],
                  [2, t("Train BS2, test BS1", "Latih BS2, uji BS1")],
                ]),
              ],
              [t("Target", "Target"), "target", "stack", 2, opts("target", [["9c", t("9 types", "9 jenis")], ["bin", t("attack or not", "serangan atau bukan")]])],
            ] as const
          ).map(([label, key, variant, cols, options]) => (
            <div key={key} className="flex flex-col gap-1">
              <span className="text-[11.5px] font-medium text-ink-3">{label}</span>
              <SegmentedControl
                label={label}
                variant={variant}
                columns={cols}
                options={options as SegOption<string>[]}
                value={String(cur[key])}
                onChange={(v) => go({ [key]: key === "train_bs" ? Number(v) : v } as Partial<Cfg>)}
              />
            </div>
          ))}
        </div>

        <div data-tour="budget" className="flex flex-col gap-1.5 border-t border-line pt-3">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="noc-budget-slider" className="text-[11.5px] font-medium text-ink-3">
              {t("False alarm budget", "Anggaran alarm NOC")}
            </label>
            <span className="num rounded bg-panel px-1.5 py-0.5 text-[11.5px] font-semibold text-ink border border-line">
              {b}/{t("h", "jam")}
            </span>
          </div>
          <input
            id="noc-budget-slider"
            type="range"
            min={1}
            max={100}
            value={b}
            disabled={dataA}
            onChange={(e) => setB(Number(e.target.value))}
            aria-label={t("False alarms per hour the NOC can handle", "Alarm palsu per jam yang sanggup ditangani NOC")}
            className="h-[44px] w-full accent-signal disabled:opacity-50 lg:h-7"
          />
          <p className="m-0 text-[11.5px] leading-snug text-ink-3">
            {dataA
              ? t("Original data has no honest false alarm count, so the budget is off.", "Data asli tidak punya hitungan alarm palsu yang jujur, jadi anggaran dinonaktifkan.")
              : t("The limits of 1 and 100 are illustrative only.", "Batas 1 dan 100 hanya ilustrasi.")}
          </p>
        </div>
      </SidebarControls>

      <WordReveal as="h1" text={title} />

      {!a || !k ? (
        <section className="flex flex-col gap-2 rounded-card border border-line border-l-4 border-l-na bg-panel p-5 shadow-(--shadow-card)">
          <StatusChip status="na" label={t("Not tested", "Tidak dieksperimenkan")} />
          <p className="m-0 text-ink-2">
            {t(
              "No experiment covers this combination. Change one option above to see a verdict.",
              "Belum ada eksperimen untuk kombinasi ini. Ubah satu pilihan di atas untuk melihat vonis.",
            )}
          </p>
        </section>
      ) : (
        <>
          {/* R-B */}
          <div data-tour="verdict" className="flex flex-col gap-2">
            <VerdictBanner verdict={a.verdict} headline={a.headline[lang]} />
            {a.reasons.length > 1 && (
              <p className="m-0 text-[12.5px] text-ink-3">
                {t("Other reasons: ", "Alasan lain: ")}
                {a.reasons
                  .slice(1, 3)
                  .map((r) => r.text[lang])
                  .join(" ")}
              </p>
            )}
          </div>

          {/* R-C */}
          <div data-testid="kpis" className="grid grid-cols-1 gap-4 min-[560px]:grid-cols-2 lg:grid-cols-4">
            <StatTile
              label={t("Attacks caught", "Serangan tertangkap")}
              value={`${fmt(k.caught_in_10, { digits: 1, lang })} / 10`}
              meaning={t("attacks caught at the other site", "serangan tertangkap di BS uji")}
              href="#per-class"
            />
            <StatTile
              label={t("False alarms per hour", "Alarm palsu per jam")}
              value={alarm == null ? t("not computed", "tidak dihitung") : alarm < 1 ? "< 1" : fmt(alarm, { digits: 1, lang })}
              meaning={
                alarm == null
                  ? t("Original labels conflict, so there is no honest benign count.", "Label data asli bertentangan, jadi hitungan normal tidak jujur.")
                  : t("per hour, per flow, at the other site", "per jam, per flow, di BS uji")
              }
              tag="estimate"
              href={`/replay?${new URLSearchParams({ model: cur.model, feat: cur.feat, train: String(cur.train_bs) })}`}
            />
            <StatTile
              label={t("Score", "Skor")}
              value={`${k.lab_macro_f1 == null ? "–" : fmt(k.lab_macro_f1, { digits: 4, lang })} → ${fmt(k.cross_macro_f1, { digits: 4, lang })}`}
              meaning={t("score in the lab → at the new BS", "skor di lab → di BS baru")}
              href="/#site"
            />
            <StatTile
              label={t("Gates", "Gate")}
              value={t(`${k.gates_passed} of ${k.gates_total}`, `${k.gates_passed} dari ${k.gates_total}`)}
              meaning={t("gates passed", "gate lolos")}
              href="#gates"
            />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* R-D */}
            <section id="gates" data-testid="gates" data-tour="gates" className="rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5">
              <h2 className="m-0 mb-2 text-lg font-semibold">{t("5 audit gates", "5 gate audit")}</h2>
              {a.gates.map((g) => (
                <GateRow
                  key={g.id}
                  gate={gateLabel(g.id, lang)}
                  status={g.status as Status}
                  why={g.why[lang]}
                  evidenceHref={g.evidence.run_key ? `/evidence/${encodeURIComponent(g.evidence.run_key)}` : `/trust#${g.evidence.finding}`}
                />
              ))}
              <p className="m-0 mt-3 flex flex-wrap items-center gap-2 text-[12.5px] text-ink-3">
                <SourceTag kind="heuristic" />
                {t("Thresholds are heuristics not yet calibrated with operators.", "Ambang adalah heuristik yang belum dikalibrasi dengan operator.")}
              </p>
            </section>

            {/* R-E */}
            <section id="per-class" className="rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5">
              <h2 className="m-0 mb-2 text-lg font-semibold">{t("Per attack type (x of 10 caught)", "Per jenis serangan (x dari 10 tertangkap)")}</h2>
              {a.classes.map((c) => (
                <Link
                  key={c.cls}
                  data-testid={`class-${c.cls}`}
                  className="block no-underline"
                  href={`/evidence/${encodeURIComponent(a.cross_key.replace(/\|(P3[ab])\|/, "|$1|0|"))}?row=${c.cls}`}
                >
                  <AttackBar
                    cls={CLASS_NAME[c.cls] ?? c.cls}
                    det={c.det}
                    flowDet={c.flow_rec}
                    missed={c.missed ?? 0}
                    status={c.status as Status}
                  />
                </Link>
              ))}
              <p className="m-0 mt-3 text-[12.5px] text-ink-3">
                {t(
                  "ICMP Flood has only two flows, so it cannot be assessed.",
                  "ICMP Flood hanya punya dua flow, jadi tidak bisa dinilai.",
                )}
              </p>
            </section>
          </div>

          {/* R-H */}
          <Signoff configKey={a.cross_key} budget={b} />

          <div className="no-print flex flex-wrap gap-2">
            <button type="button" data-testid="download-json" onClick={download} className={ctl}>
              {t("Download JSON", "Unduh JSON")}
            </button>
            <button type="button" data-testid="print" onClick={() => window.print()} className={ctl}>
              {t("Print", "Cetak")}
            </button>
          </div>

          {/* R-G */}
          {a.alternatives.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="m-0 text-lg font-semibold">{t("Quick compare", "Bandingkan cepat")}</h2>
              {data.counts.ready === 0 && (
                <p className="m-0 text-ink-2">{t("No configuration is Ready without local validation.", "Tidak ada konfigurasi yang Siap tanpa validasi lokal.")}</p>
              )}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                {a.alternatives.map((key) => {
                  const alt = byKey.get(key);
                  if (!alt?.assessment) return null;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => {
                        go(alt.cfg);
                        window.scrollTo({ top: 0, behavior: "smooth" });
                      }}
                      className="flex min-h-[44px] cursor-pointer flex-col items-start gap-2 rounded-card border border-line bg-panel p-4 text-left shadow-(--shadow-card) hover:border-line-2"
                    >
                      <StatusChip status={alt.assessment.verdict} />
                      <span className="text-sm font-semibold text-ink">
                        {MODELS[alt.cfg.model]}, {featLabel(alt.cfg.feat)}, {dir(alt.cfg.train_bs)}
                      </span>
                    </button>
                  );
                })}
              </div>
            </section>
          )}

          {/* R-I */}
          <ShowMath>
            <dl className="num m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[12.5px]">
              <dt>{t("macro-F1 lab", "macro-F1 lab")}</dt>
              <dd className="m-0">{k.lab_macro_f1 == null ? "–" : fmt(k.lab_macro_f1, { digits: 4, lang })}</dd>
              <dt>macro-F1 {t("other BS", "BS lain")}</dt>
              <dd className="m-0">{fmt(a.raw.cross.macro_f1, { digits: 4, lang })}</dd>
              <dt>{t("flow macro-F1", "flow macro-F1")}</dt>
              <dd className="m-0">{fmt(a.raw.cross.flow_macro_f1, { digits: 4, lang })}</dd>
              <dt>{t("FPR / flow FPR", "FPR / flow FPR")}</dt>
              <dd className="m-0">
                {fmt(a.raw.cross.fpr, { digits: 6, lang })} / {fmt(a.raw.cross.flow_fpr, { digits: 6, lang })}
              </dd>
              <dt>{t("Benign per hour (records / flows)", "Benign per jam (record / flow)")}</dt>
              <dd className="m-0">
                {a.raw.rates ? `${fmt(a.raw.rates.records_per_hour, { digits: 0, lang })} / ${fmt(a.raw.rates.flows_per_hour, { digits: 0, lang })}` : "–"}
              </dd>
              <dt>{t("False alarms per hour (record)", "Alarm palsu per jam (record)")}</dt>
              <dd className="m-0">{k.false_alarms_per_hour_record == null ? "–" : fmt(k.false_alarms_per_hour_record, { digits: 2, lang })}</dd>
              <dt>{t("Gate values", "Nilai gate")}</dt>
              <dd className="m-0">
                {a.gates.map((g) => `${g.id}=${g.value == null ? "–" : fmt(g.value, { digits: 4, lang })}`).join(" · ")}{" "}
                <SourceTag kind="heuristic" />
              </dd>
              <dt>{t("Run keys", "Kunci run")}</dt>
              <dd className="m-0 break-all">
                {a.cross_key} · {a.lab_key}
              </dd>
            </dl>
            <table className="num mt-3 w-full text-left text-[12.5px]">
              <thead>
                <tr>
                  <th>{t("Class", "Kelas")}</th>
                  <th>det</th>
                  <th>flow_rec</th>
                </tr>
              </thead>
              <tbody>
                {a.classes.map((c) => (
                  <tr key={c.cls}>
                    <td>{CLASS_NAME[c.cls] ?? c.cls}</td>
                    <td>{fmt(c.det, { digits: 4, lang })}</td>
                    <td>{c.flow_rec == null ? "–" : fmt(c.flow_rec, { digits: 4, lang })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mb-0 mt-3">
              <a href={`${API_BASE}/readiness/report?${q}`} className="font-semibold text-ink underline">
                {t("Download the JSON report", "Unduh laporan JSON")}
              </a>
            </p>
          </ShowMath>
        </>
      )}

      {/* R-J */}
      <p className="m-0 text-[12.5px] text-ink-3">
        {t(
          "Another BS in this data also means a different session, recording day, and attacker device. Results do not yet apply to an operator network.",
          "BS lain dalam data ini juga berarti sesi, hari rekam, dan perangkat penyerang yang berbeda. Hasil belum berlaku untuk jaringan operator.",
        )}{" "}
        <Link href="/trust#limits" className="font-semibold text-ink underline">
          {t("Read the limitations", "baca keterbatasan")}
        </Link>
      </p>
    </div>
  );
}
