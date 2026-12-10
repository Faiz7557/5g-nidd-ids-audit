"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AskContext } from "@/components/ask-panel";
import { SegmentedControl } from "@/components/segmented-control";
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
  const btn = "inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold disabled:cursor-not-allowed disabled:opacity-50 md:min-h-8";

  return (
    <div className="flex flex-col gap-6">
      <AskContext value={{ page: "check" }} />
      <header className="flex flex-col gap-2">
        <h1 className="m-0 text-2xl font-semibold">{t("Check your data", "Cek data Anda")}</h1>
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
        className={`flex flex-col items-start gap-3 rounded-card border-2 border-dashed p-5 ${over ? "border-ink bg-panel" : "border-line-2"}`}
      >
        <p className="m-0 text-sm text-ink-2">{t("Drop a CSV file here, or choose one.", "Taruh file CSV di sini, atau pilih file.")}</p>
        <input ref={input} data-testid="file" type="file" accept=".csv,text/csv" disabled={busy} onChange={(e) => upload(e.target.files?.[0])} className="max-w-full text-sm" />
        <p className="m-0 text-xs text-ink-3">{t("CSV, up to 50 MB, up to 300,000 rows.", "CSV, maksimal 50 MB, maksimal 300.000 baris.")}</p>
        {err && (
          <p role="alert" data-testid="check-error" className="m-0 text-sm font-semibold text-fail-ink">
            {err}
          </p>
        )}
      </section>

      <section aria-label={t("Model", "Model")} className="flex flex-wrap items-start gap-x-6 gap-y-3">
        <SegmentedControl
          label={t("Live model", "Model live")}
          value={model}
          onChange={setModel}
          options={[
            { value: "xgb", label: "XGBoost", disabled: !has((e) => e.model === "xgb") },
            { value: "dt", label: "Decision Tree", disabled: !has((e) => e.model === "dt") },
          ]}
        />
        <SegmentedControl
          label={t("Features", "Fitur")}
          value={feat}
          onChange={setFeat}
          options={[
            { value: "F2", label: t("46 features", "46 fitur") },
            { value: "F3", label: t("Without TTL/hop", "Tanpa TTL/hop") },
          ]}
        />
        <SegmentedControl
          label={t("Trained on", "Dilatih di")}
          value={train}
          onChange={setTrain}
          options={[
            { value: "1", label: "BS1" },
            { value: "2", label: "BS2" },
          ]}
        />
      </section>

      <section data-tour="check-samples" aria-label={t("Samples", "Sampel")} className="flex flex-col gap-2">
        <p className="m-0 text-sm text-ink-2">{t("No data yet? Use a sample.", "Belum punya data? Pakai sampel.")}</p>
        <div className="flex flex-wrap gap-2">
          {[1, 2].map((bs) => (
            <button key={bs} type="button" disabled={busy} onClick={() => sample(bs)} className={btn}>
              {t(`Try sample BS${bs}`, `Coba sampel BS${bs}`)}
            </button>
          ))}
          {[1, 2].map((bs) => (
            <a key={bs} href={`${API_BASE}/samples/${bs}.csv`} download className={`${btn} underline`}>
              {t(`Download sample BS${bs} CSV`, `Unduh CSV sampel BS${bs}`)}
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
