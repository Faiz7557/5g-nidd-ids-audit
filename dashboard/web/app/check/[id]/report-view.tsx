"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { AskContext } from "@/components/ask-panel";
import { GateRow } from "@/components/gate-row";
import { SidebarControls } from "@/components/sidebar-context";
import { StatTile } from "@/components/stat-tile";
import { VerdictBanner } from "@/components/verdict-banner";
import { ApiError, api } from "@/lib/api";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";
import { gateLabel } from "@/lib/names";
import type { Status } from "@/components/status-chip";

type Bi = { id: string; en: string };
interface Report {
  file: { rows: number; has_labels: boolean; has_tuple: boolean; has_time: boolean };
  checks: { id: string; status: Status; value: number | null; why: Bi }[];
  predictions: { by_class: { cls: string; n: number }[]; alarms: number };
  metrics: { macro_f1: number; fpr: number; flow_macro_f1: number | null; classes: { cls: string; n: number; det: number; rec: number | null; status: string }[] } | null;
  gates: { id: string; status: Status; why: Bi }[];
  verdict: "ready" | "validate" | "not_ready" | null;
  headline: Bi;
}
interface Check {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  step: string;
  error: Bi | null;
  filename: string;
  rows: number | null;
  model_id: string;
  report: Report | null;
}

const STEPS = ["received", "schema", "checks", "predict", "done"] as const;
const STEP_LABEL: Record<string, [string, string]> = {
  received: ["Received", "Diterima"],
  schema: ["Structure checked", "Struktur dicek"],
  checks: ["Traps checked", "Jebakan dicek"],
  predict: ["Predicted", "Diprediksi"],
  done: ["Done", "Selesai"],
};

export function ReportView({ id }: { id: string }) {
  const { lang } = useLang();
  const [c, setC] = useState<Check | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let dead = false;
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const r = await api<Check>(`/check/${encodeURIComponent(id)}`);
        if (dead) return;
        setC(r);
        setErr(null);
        if (r.status === "done" || r.status === "failed") return;
      } catch (e) {
        if (dead) return;
        setErr(e instanceof ApiError ? e.message : (lang === "en" ? "Something went wrong. Try again." : "Ada yang salah. Coba lagi."));
        if (e instanceof ApiError && e.status === 404) return;
      }
      timer = setTimeout(poll, 1000);
    };
    void poll();
    return () => {
      dead = true;
      clearTimeout(timer);
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps -- lang only picks the error text; a language switch must not restart polling
  }, [id]);

  const download = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(c?.report, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `nidd-check-${id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const r = c?.report;
  const stepIdx = STEPS.indexOf((c?.step ?? "received") as (typeof STEPS)[number]);
  return (
    <div className="flex flex-col gap-6">
      <AskContext value={{ page: "check", check_id: id }} />
      <SidebarControls title={t("Check report", "Laporan cek")} summary={c?.filename ?? null}>
        <div className="flex flex-col gap-1 text-[12.5px]">
          <Link href="/check" className="flex min-h-[44px] items-center rounded-ctl border border-line bg-panel px-2.5 font-semibold text-ink no-underline hover:border-line-2 lg:min-h-7">
            ← {t("Upload another CSV", "Unggah CSV lain")}
          </Link>
          {c && (
            <p className="m-0 px-1 pt-1 text-[11.5px] text-ink-3">
              {c.filename} · {c.model_id}
            </p>
          )}
        </div>
      </SidebarControls>
      <header className="flex flex-col gap-1">
        <h1 className="m-0 text-2xl font-semibold">{t("Check report", "Laporan cek data")}</h1>
        {c && (
          <p className="m-0 text-sm text-ink-3">
            {c.filename} · {c.model_id}
            {c.rows !== null && ` · ${fmt(c.rows, { lang })} ${t("rows", "baris")}`}
          </p>
        )}
      </header>

      {err && !c && (
        <p role="alert" className="m-0 text-sm font-semibold text-fail-ink">
          {err}{" "}
          <Link href="/check" className="underline">
            {t("Back to upload", "Kembali ke unggah")}
          </Link>
        </p>
      )}

      {c && c.status !== "done" && c.status !== "failed" && (
        <ol data-tour="check-progress" data-testid="progress" aria-live="polite" className="m-0 flex list-none flex-wrap gap-x-5 gap-y-2 p-0 text-sm">
          {STEPS.map((s, i) => (
            <li key={s} className={i < stepIdx ? "text-pass-ink" : i === stepIdx ? "font-semibold text-ink" : "text-ink-3"}>
              {i < stepIdx ? "✓ " : i === stepIdx ? "… " : ""}
              {t(...STEP_LABEL[s])}
            </li>
          ))}
        </ol>
      )}

      {c?.status === "failed" && (
        <section data-testid="check-failed" className="rounded-card border border-line border-l-4 border-l-fail bg-panel p-4">
          <p className="m-0 font-semibold">{c.error ? c.error[lang] : t("The check failed.", "Cek gagal.")}</p>
          <Link href="/check" className="text-sm underline">
            {t("Try another file", "Coba file lain")}
          </Link>
        </section>
      )}

      {c?.status === "done" && r && (
        <>
          {r.verdict ? (
            <VerdictBanner verdict={r.verdict} headline={r.headline[lang]} />
          ) : (
            <section data-testid="verdict" className="rounded-card border border-line bg-panel p-4 text-lg font-medium md:p-5">
              {r.headline[lang]}
            </section>
          )}

          <section aria-label={t("Data checks", "Cek data")} className="rounded-card border border-line bg-panel px-4 shadow-(--shadow-card)">
            {r.checks.map((k) => (
              <GateRow key={k.id} gate={gateLabel(k.id, lang)} status={k.status} why={k.why[lang]} evidenceHref="/trust" />
            ))}
          </section>

          {r.gates.length > 0 && (
            <section aria-label={t("Readiness gates", "Gate kesiapan")} className="rounded-card border border-line bg-panel px-4 shadow-(--shadow-card)">
              {r.gates.map((g) => (
                <GateRow key={g.id} gate={gateLabel(g.id, lang)}status={g.status} why={g.why[lang]} evidenceHref="/evidence" />
              ))}
            </section>
          )}

          <section aria-label={t("Predictions", "Prediksi")} className="flex flex-col gap-2">
            <h2 className="m-0 text-lg font-semibold">{t("Predictions", "Prediksi")}</h2>
            <p className="m-0 text-sm text-ink-2">
              {t("Alarms raised", "Alarm yang muncul")}: {fmt(r.predictions.alarms, { lang })} / {fmt(r.file.rows, { lang })}
            </p>
            <ul className="m-0 flex list-none flex-wrap gap-x-5 gap-y-1 p-0 text-sm text-ink-2">
              {r.predictions.by_class.map((p) => (
                <li key={p.cls}>
                  {p.cls}: {fmt(p.n, { lang })}
                </li>
              ))}
            </ul>
          </section>

          {r.metrics && (
            <section aria-label={t("Metrics", "Metrik")} className="flex flex-col gap-3">
              <h2 className="m-0 text-lg font-semibold">{t("Metrics", "Metrik")}</h2>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
                <StatTile label={t("Average score", "Skor rata-rata")} value={fmt(r.metrics.macro_f1, { lang })} meaning={t("Average over the classes in your file", "Rata-rata atas kelas di file Anda")} />
                <StatTile label={t("False alarm rate", "Tingkat alarm palsu")} value={fmt(r.metrics.fpr, { pct: true, lang })} meaning={t("Benign rows that raised an alarm", "Baris Benign yang memicu alarm")} />
                <StatTile label={t("Score per flow", "Skor per flow")} value={fmt(r.metrics.flow_macro_f1, { lang })} meaning={t("Scored per flow, not per row", "Dinilai per flow, bukan per baris")} />
              </div>
            </section>
          )}

          <div className="no-print flex flex-wrap gap-2">
            <button
              type="button"
              data-testid="download-json"
              onClick={download}
              className="inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold md:min-h-8"
            >
              {t("Download JSON", "Unduh JSON")}
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold md:min-h-8"
            >
              {t("Print", "Cetak")}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
