"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AskContext } from "@/components/ask-panel";
import { SegmentedControl } from "@/components/segmented-control";
import { SidebarControls } from "@/components/sidebar-context";
import { WordReveal } from "@/components/word-reveal";
import { ApiError, API_BASE, api } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";

interface Entry {
  id: string;
  model: string;
  feat: string;
  train_bs: number;
}

export function UploadForm() {
  const router = useRouter();
  const { lang } = useLang(); // t() is render-only; handlers pick the string by hand
  const input = useRef<HTMLInputElement>(null);
  const [models, setModels] = useState<Entry[]>([]);
  const [model, setModel] = useState("xgb");
  const [feat, setFeat] = useState("F3");
  const [train, setTrain] = useState("2");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);

  useEffect(() => {
    api<Entry[]>("/models").then(setModels, () => setModels([]));
  }, []);
  const modelId = `${model}-${feat}-bs${train}`;
  const has = (f: (e: Entry) => boolean) => models.length === 0 || models.some(f);

  const go = async (path: string, init: RequestInit) => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api<{ id: string }>(path, init);
      router.push(`/check/${r.id}`);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : (lang === "en" ? "Something went wrong. Try again." : "Ada yang salah. Coba lagi."));
      setBusy(false);
    }
  };
  const upload = (f: File | undefined) => {
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".csv")) {
      setErr((lang === "en" ? "CSV files only." : "Hanya file CSV."));
      if (input.current) input.current.value = "";
      return;
    }
    const fd = new FormData();
    fd.append("file", f);
    fd.append("model_id", modelId);
    void go("/check", { method: "POST", body: fd });
  };
  const sample = (bs: number) => go(`/check/sample/${bs}?model_id=${encodeURIComponent(modelId)}`, { method: "POST" });
  const btn = "inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold transition-colors hover:bg-panel-2 disabled:cursor-not-allowed disabled:opacity-50 md:min-h-8";

  return (
    <div className="flex flex-col gap-6">
      <AskContext value={{ page: "check" }} />
      <SidebarControls
        title={t("Evaluation model", "Model uji")}
        summary={`${model.toUpperCase()} · ${feat === "F2" ? t("46 features", "46 fitur") : t("No TTL/hop", "Tanpa TTL/hop")} · BS${train}`}
      >
        <div data-tour="check-model" aria-label={t("Model", "Model")} className="flex flex-col gap-3">
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Live model", "Model live")}</span>
            <SegmentedControl
              label={t("Live model", "Model live")}
              variant="grid"
              columns={2}
              value={model}
              onChange={setModel}
              options={[
                { value: "xgb", label: "XGBoost", disabled: !has((e) => e.model === "xgb") },
                { value: "dt", label: "Decision Tree", disabled: !has((e) => e.model === "dt") },
              ]}
            />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Features", "Fitur")}</span>
            <SegmentedControl
              label={t("Features", "Fitur")}
              variant="grid"
              columns={2}
              value={feat}
              onChange={setFeat}
              options={[
                { value: "F2", label: t("46 features", "46 fitur") },
                { value: "F3", label: t("Without TTL/hop", "Tanpa TTL/hop") },
              ]}
            />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Trained on", "Dilatih di")}</span>
            <SegmentedControl
              label={t("Trained on", "Dilatih di")}
              variant="grid"
              columns={2}
              value={train}
              onChange={setTrain}
              options={[
                { value: "1", label: "BS1" },
                { value: "2", label: "BS2" },
              ]}
            />
          </div>
        </div>
      </SidebarControls>

      <header className="flex flex-col gap-2">
        <WordReveal as="h1" text={t("Check your data", "Cek data Anda")} />
        <p className="m-0 max-w-2xl text-ink-2">
          {t(
            "Upload an Argus CSV from your base station. We check for the traps and test our model on it.",
            "Unggah CSV Argus dari base station Anda. Kami periksa jebakannya dan menguji model kami di atasnya.",
          )}
        </p>
      </header>

      <section
        data-tour="check-drop"
        aria-label={t("Upload", "Unggah")}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          upload(e.dataTransfer.files[0]);
        }}
        className={`flex flex-col items-start gap-3 rounded-card border-2 border-dashed p-6 transition-colors ${over ? "border-signal bg-signal-soft/30" : "border-line-2 bg-panel"}`}
      >
        <p className="m-0 text-sm font-medium text-ink">{t("Drop a CSV file here, or choose one.", "Taruh file CSV di sini, atau pilih file.")}</p>
        <input ref={input} data-testid="file" type="file" accept=".csv,text/csv" disabled={busy} onChange={(e) => upload(e.target.files?.[0])} className="max-w-full text-sm" />
        <p className="m-0 text-xs text-ink-3">{t("CSV, up to 50 MB, up to 300,000 rows.", "CSV, maksimal 50 MB, maksimal 300.000 baris.")}</p>
        {err && (
          <p role="alert" data-testid="check-error" className="m-0 text-sm font-semibold text-fail-ink">
            {err}
          </p>
        )}
      </section>

      <section data-tour="check-samples" aria-label={t("Samples", "Sampel")} className="flex flex-col gap-3 rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5">
        <p className="m-0 text-sm font-medium text-ink">{t("No data yet? Use a sample.", "Belum punya data? Pakai sampel.")}</p>
        <div className="flex flex-wrap items-center gap-2">
          {[1, 2].map((bs) => (
            <button key={bs} type="button" disabled={busy} onClick={() => sample(bs)} className={`${btn} bg-ink text-ground! hover:opacity-90`}>
              {t(`Try sample BS${bs}`, `Coba sampel BS${bs}`)}
            </button>
          ))}
          {[1, 2].map((bs) => (
            <a key={bs} href={`${API_BASE}/samples/${bs}.csv`} download className={`${btn} bg-panel text-ink-2`}>
              {t(`Download sample BS${bs} CSV`, `Unduh CSV sampel BS${bs}`)}
            </a>
          ))}
        </div>
      </section>

      <section aria-label={t("What gets checked", "Yang diperiksa")} className="rounded-card border border-line bg-panel-2 p-4">
        <p className="m-0 mb-2 text-[12.5px] font-semibold text-ink">
          {t("8 automatic checks before scoring (U1–U8)", "8 pemeriksaan otomatis sebelum penilaian (U1 sampai U8)")}
        </p>
        <ul className="m-0 grid list-none gap-2 p-0 text-[12.5px] text-ink-2 sm:grid-cols-2 lg:grid-cols-4">
          <li className="rounded-ctl border border-line bg-panel p-2.5">{t("Argus column structure & types", "Struktur kolom Argus & tipe data")}</li>
          <li className="rounded-ctl border border-line bg-panel p-2.5">{t("Duplicate rows & label conflicts", "Baris duplikat & konflik label")}</li>
          <li className="rounded-ctl border border-line bg-panel p-2.5">{t("Position markers (Seq, Offset)", "Penanda posisi (Seq, Offset)")}</li>
          <li className="rounded-ctl border border-line bg-panel p-2.5">{t("TTL variation & flow coverage", "Variasi TTL & cakupan flow")}</li>
        </ul>
      </section>
    </div>
  );
}
