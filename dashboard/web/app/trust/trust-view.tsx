"use client";
import { FindingCard, type Finding } from "@/components/finding-card";
import { SidebarControls } from "@/components/sidebar-context";
import { Skeleton } from "@/components/skeleton";
import { StatusChip } from "@/components/status-chip";
import { WordReveal } from "@/components/word-reveal";
import { REPO_URL } from "@/lib/brand";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

type Bi = { id: string; en: string };
export interface TrustData {
  findings: Finding[];
  pitfalls: { id: string; name: Bi; ref: string; gate: string | null; status: string; note: Bi }[];
  protocol: { n: number; title: Bi; body: Bi; enforced_by: string[] }[];
  datasheet: { section: string; body: Bi }[];
  meta: {
    source_sha256: string;
    data_versions: { name: string; rows: number; label_id: string; label_en: string; note_id: string; note_en: string }[];
    dataset: { doi: string; license: string };
  };
}

const SHEET: Record<string, [string, string]> = {
  motivation: ["Motivation", "Tujuan"],
  composition: ["Composition", "Komposisi"],
  collection: ["Collection", "Pengumpulan"],
  preprocessing: ["Preprocessing", "Pra-pemrosesan"],
  uses: ["Uses", "Pemakaian"],
  distribution: ["Distribution", "Distribusi"],
};
const PITFALL: Record<string, { s: "pass" | "warn" | "na"; en: string; id: string }> = {
  addressed: { s: "pass", en: "Addressed", id: "Ditangani" },
  partial: { s: "warn", en: "Partly addressed", id: "Sebagian" },
  limitation: { s: "na", en: "Limitation", id: "Keterbatasan" },
};
const card = "rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5";
const h2 = "m-0 mb-3 text-lg font-semibold";

/** 03 §3.3 T-A to T-G. Anchors: #F1..#F8, #protocol, #pitfalls, #datasheet, #versions, #limits. */
export function TrustView({ data }: { data: TrustData | null }) {
  const { lang } = useLang();
  const title = t(
    "We checked the official data before using it, and found 8 traps.",
    "Kami memeriksa data resmi sebelum memakainya, dan menemukan 8 jebakan.",
  );
  if (!data)
    return (
      <div className="flex flex-col gap-4">
        <WordReveal as="h1" text={title} />
        <Skeleton shape="tile" />
        <Skeleton shape="tile" />
      </div>
    );
  const { findings, pitfalls, protocol, datasheet, meta } = data;
  const limits = (datasheet.find((d) => d.section === "limitations")?.body[lang] ?? "")
    .split("\n")
    .map((s) => s.replace(/^\d+\.\s*/, ""))
    .filter(Boolean);
  return (
    <div className="flex flex-col gap-8">
      <SidebarControls title={t("On this page", "Di halaman ini")} summary={t("8 traps · 6-step protocol", "8 jebakan · Protokol 6 langkah")}>
        <nav aria-label={t("Sections", "Bagian")} className="flex flex-col gap-0.5 text-[12.5px]">
          {[
            ["#F1", t("8 data findings", "8 temuan data")],
            ["#protocol", t("6-step protocol", "Protokol 6 langkah")],
            ["#pitfalls", t("Pitfall checklist", "Checklist pitfall")],
            ["#datasheet", t("5G-NIDD datasheet", "Datasheet 5G-NIDD")],
            ["#versions", t("Data versions", "Versi data")],
            ["#limits", t("Limitations", "Keterbatasan")],
          ].map(([href, label]) => (
            <a key={href} href={href} className="flex min-h-[44px] items-center rounded-ctl px-2 text-ink-2 no-underline transition-colors hover:bg-panel hover:text-ink lg:min-h-7">
              {label}
            </a>
          ))}
        </nav>
      </SidebarControls>
      <WordReveal as="h1" text={title} />

      {/* T-B: source_path may carry a section suffix ("file.txt §1"), the link takes the file part only. */}
      <section data-tour="findings" aria-label={t("Findings", "Temuan")} className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {findings.map((f) => (
          <div key={f.id} id={f.id} className="flex flex-col gap-2 scroll-mt-24">
            <FindingCard finding={f} logHref={`${REPO_URL}/blob/main/${f.source_path.split(" ")[0]}`} />
            {f.id === "F2" && (
              <p className="m-0 rounded-ctl border border-line bg-panel-2 p-3 text-[12.5px] text-ink-2">
                {t(
                  "Another reading: labelling per capture point may be a design decision by the dataset authors.",
                  "Tafsiran lain: pelabelan per titik perekaman bisa jadi keputusan desain pembuat dataset.",
                )}
              </p>
            )}
          </div>
        ))}
      </section>

      <section id="protocol" data-tour="protocol" data-testid="protocol" className={`${card} scroll-mt-24`}>
        <h2 className={h2}>{t("6-step protocol", "Protokol 6 langkah")}</h2>
        <ol className="m-0 flex list-none flex-col gap-3 p-0">
          {protocol.map((s) => (
            <li key={s.n} data-testid="protocol-step" className="flex gap-3">
              <span className="num mt-0.5 text-[12.5px] font-semibold text-ink-3">{s.n}</span>
              <div className="flex flex-col gap-1">
                <strong className="text-sm text-ink">{s.title[lang]}</strong>
                <span className="text-sm text-ink-2">{s.body[lang]}</span>
                <span className="text-[12.5px] text-ink-3">
                  {s.enforced_by.length
                    ? t("Checked by ", "Dijalankan oleh ") + s.enforced_by.join(", ")
                    : t("Outside the prototype", "Di luar prototipe")}
                </span>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section id="pitfalls" data-tour="pitfalls" className={`${card} scroll-mt-24`}>
        <h2 className={h2}>{t("Pitfall checklist", "Checklist pitfall")}</h2>
        <ul className="m-0 flex list-none flex-col gap-3 p-0">
          {pitfalls.map((p) => {
            const m = PITFALL[p.status] ?? PITFALL.limitation;
            return (
              <li key={p.id} data-testid="pitfall" className="flex flex-col gap-1 border-t border-line pt-3 first:border-t-0 first:pt-0 md:flex-row md:items-start md:gap-4">
                <div className="flex shrink-0 flex-wrap items-center gap-2 md:w-72">
                  <StatusChip status={m.s} label={lang === "en" ? m.en : m.id} size="sm" />
                  <strong className="text-sm text-ink">{p.name[lang]}</strong>
                  {p.gate && <span className="num text-[12.5px] text-ink-3">{p.gate}</span>}
                </div>
                <p className="m-0 text-sm text-ink-2">
                  {p.note[lang]} <span className="text-ink-3">({p.ref})</span>
                </p>
              </li>
            );
          })}
        </ul>
      </section>

      <section id="datasheet" className={`${card} scroll-mt-24`}>
        <h2 className={h2}>{t("5G-NIDD datasheet", "Datasheet 5G-NIDD")}</h2>
        <dl className="m-0 grid grid-cols-1 gap-x-6 gap-y-3 md:grid-cols-[10rem_1fr]">
          {datasheet
            .filter((d) => d.section !== "limitations")
            .map((d) => (
              <div key={d.section} className="contents">
                <dt className="text-[12.5px] font-semibold text-ink-3">{SHEET[d.section]?.[lang === "en" ? 0 : 1] ?? d.section}</dt>
                <dd className="m-0 text-sm text-ink-2">{d.body[lang]}</dd>
              </div>
            ))}
        </dl>
      </section>

      <section id="versions" className={`${card} scroll-mt-24`}>
        <h2 className={h2}>{t("Data versions", "Versi data")}</h2>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="text-[12.5px] text-ink-3">
                <th className="py-1 pr-4 font-semibold">{t("Version", "Versi")}</th>
                <th className="py-1 pr-4 text-right font-semibold">{t("Rows", "Baris")}</th>
                <th className="py-1 font-semibold">{t("Meaning", "Arti")}</th>
              </tr>
            </thead>
            <tbody>
              {meta.data_versions.map((v) => (
                <tr key={v.name} className="border-t border-line align-top">
                  <th scope="row" className="num py-2 pr-4 font-semibold text-ink">{v.name}</th>
                  <td className="num py-2 pr-4 text-right text-ink-2">{fmt(v.rows, { digits: 0, lang })}</td>
                  <td className="py-2 text-ink-2">
                    <strong className="text-ink">{lang === "en" ? v.label_en : v.label_id}.</strong> {lang === "en" ? v.note_en : v.note_id}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="m-0 mt-3 break-all text-[12.5px] text-ink-3">
          {t("Source file SHA-256: ", "SHA-256 berkas sumber: ")}
          <span className="num">{meta.source_sha256}</span>
        </p>
      </section>

      <section id="limits" data-testid="limits" className={`${card} scroll-mt-24`}>
        <h2 className={h2}>{t("Limitations", "Keterbatasan")}</h2>
        <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-sm text-ink-2">
          {limits.map((l, i) => (
            <li key={i}>{l}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
