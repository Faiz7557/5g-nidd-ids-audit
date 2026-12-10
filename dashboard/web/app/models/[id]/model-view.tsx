"use client";
import Link from "next/link";
import { SidebarControls } from "@/components/sidebar-context";
import { Skeleton } from "@/components/skeleton";
import { WordReveal } from "@/components/word-reveal";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

type Bi = { id: string; en: string };
type Num = number | null;
export interface ModelData {
  model: {
    id: string;
    model: string;
    feat: string;
    data: string;
    train_bs: number;
    target: string;
    n_train: number;
    trained_at: string;
    params: Record<string, unknown>;
    cross_metrics: Record<string, number | null>;
    kaggle_config_key: string | null;
  };
  kaggle: { macro_f1: Num; flow_macro_f1: Num; fpr: Num; flow_fpr: Num; rep0_key: string } | null;
  kaggle_classes: { cls: string; det: Num; rec: Num; flow_rec: Num }[];
  weaknesses: Bi[];
  intended_use: Bi;
  not_intended: Bi;
}

const card = "rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5";
const h2 = "m-0 mb-3 text-lg font-semibold";
const MODEL = { dt: "Decision Tree", xgb: "XGBoost", rf: "Random Forest" } as Record<string, string>;

/** 03 §3.7. */
export function ModelView({ data, id }: { data: ModelData | null; id: string }) {
  const { lang } = useLang();
  if (!data)
    return (
      <div className="flex flex-col gap-4">
        <WordReveal as="h1" text={id} />
        <Skeleton shape="tile" />
      </div>
    );
  const { model: m, kaggle, kaggle_classes, weaknesses, intended_use, not_intended } = data;
  const other = m.train_bs === 1 ? 2 : 1;
  const f4 = (n: Num | undefined) => fmt(n ?? null, { digits: 4, lang });
  return (
    <div className="flex flex-col gap-8">
      <SidebarControls title={t("Model card", "Kartu model")} summary={`${MODEL[m.model] ?? m.model} · ${m.feat} · BS${m.train_bs}`}>
        <nav aria-label={t("Sections", "Bagian")} className="flex flex-col gap-0.5 text-[12.5px]">
          {[
            ["#summary", t("Summary", "Ringkasan")],
            ["#use", t("Intended use", "Penggunaan")],
            ["#training", t("Training data", "Data latih")],
            ["#params", t("Parameters", "Parameter")],
            ["#metrics", t("Metrics", "Metrik")],
            ["#weaknesses", t("Known weaknesses", "Kelemahan")],
          ].map(([href, label]) => (
            <a key={href} href={href} className="flex min-h-[44px] items-center rounded-ctl px-2 text-ink-2 no-underline transition-colors hover:bg-panel hover:text-ink lg:min-h-7">
              {label}
            </a>
          ))}
        </nav>
      </SidebarControls>
      <WordReveal as="h1" text={`${MODEL[m.model] ?? m.model} · ${m.feat} · BS${m.train_bs}`} />

      <section id="summary" className={card}>
        <h2 className={h2}>{t("Summary", "Ringkasan")}</h2>
        <p className="m-0 text-sm text-ink-2">
          {t(
            `${MODEL[m.model] ?? m.model} trained on base station ${m.train_bs}, tested on base station ${other}.`,
            `${MODEL[m.model] ?? m.model} dilatih di base station ${m.train_bs}, diuji di base station ${other}.`,
          )}
        </p>
      </section>

      <section id="use" className={card}>
        <h2 className={h2}>{t("Intended use", "Penggunaan yang dimaksud")}</h2>
        <p className="m-0 text-sm text-ink-2">
          {t(
            "Evaluate before installing. It reads traffic after the GTP-U tunnel is removed on the MEC server side.",
            "Evaluasi sebelum dipasang. Model membaca trafik setelah terowongan GTP-U dilepas di sisi server MEC.",
          )}
        </p>
        <p className="m-0 mt-2 text-sm text-ink-2">{intended_use[lang]}</p>
        <h3 className="m-0 mb-1 mt-3 text-sm font-semibold">{t("Not intended for", "Tidak dimaksud untuk")}</h3>
        <p className="m-0 text-sm text-ink-2">
          {t("Blocking traffic. ", "Memblokir trafik. ")}
          {not_intended[lang]}
        </p>
      </section>

      <section id="training" className={card}>
        <h2 className={h2}>{t("Training data", "Data latih")}</h2>
        <p className="num m-0 text-sm text-ink-2">
          BS{m.train_bs} · {t("data version", "versi data")} {m.data} · {fmt(m.n_train, { digits: 0, lang })} {t("rows", "baris")} · {m.trained_at}
        </p>
        <p className="num m-0 mt-1 text-sm text-ink-2">
          {t("Features", "Fitur")} {m.feat} · {t("target", "target")} {m.target}
        </p>
      </section>

      <section id="params" className={card}>
        <h2 className={h2}>{t("Parameters", "Parameter")}</h2>
        <p className="m-0 mb-2 text-sm text-ink-2">{t("Chosen once, on seed 0 and fold 0.", "Dipilih sekali, pada seed 0 dan fold 0.")}</p>
        <dl className="num m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          {Object.entries(m.params).map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-ink-3">{k}</dt>
              <dd className="m-0">{String(v)}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section id="metrics" className={card}>
        <h2 className={h2}>{t(`Metrics (train BS${m.train_bs}, test BS${other})`, `Metrik (latih BS${m.train_bs}, uji BS${other})`)}</h2>
        <dl className="num m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-ink-3">{t("This live model: macro-F1", "Model live ini: macro-F1")}</dt>
          <dd className="m-0">{f4(m.cross_metrics.macro_f1)}</dd>
          <dt className="text-ink-3">{t("This live model: macro-F1 per flow", "Model live ini: macro-F1 per flow")}</dt>
          <dd className="m-0">{f4(m.cross_metrics.flow_macro_f1)}</dd>
          {kaggle && (
            <>
              <dt className="text-ink-3">{t("Matching Kaggle run: macro-F1", "Run Kaggle setara: macro-F1")}</dt>
              <dd className="m-0">
                <Link href={`/evidence/${encodeURIComponent(kaggle.rep0_key)}`}>{f4(kaggle.macro_f1)}</Link>
              </dd>
              <dt className="text-ink-3">{t("Matching Kaggle run: per flow", "Run Kaggle setara: per flow")}</dt>
              <dd className="m-0">{f4(kaggle.flow_macro_f1)}</dd>
            </>
          )}
        </dl>
        {kaggle_classes.length > 0 && (
          <ul className="num m-0 mt-3 flex list-none flex-col gap-1 p-0 text-sm text-ink-2">
            {kaggle_classes.map((c) => (
              <li key={c.cls}>
                {c.cls}: {t("detection", "deteksi")} {f4(c.det)}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section id="weaknesses" className={card}>
        <h2 className={h2}>{t("Known weaknesses", "Kelemahan yang diketahui")}</h2>
        <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-sm text-ink-2">
          {weaknesses.map((w, i) => (
            <li key={i}>{w[lang]}</li>
          ))}
        </ul>
      </section>

      <p className="m-0">
        <Link href={`/replay?model=${encodeURIComponent(m.id)}`}>{t("Open Replay with this model", "Buka Replay dengan model ini")}</Link>
      </p>
    </div>
  );
}
