"use client";
import { useEffect, useState, useSyncExternalStore } from "react";
import { ApiError, api } from "@/lib/api";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";
import { SourceTag } from "@/components/source-tag";
import { StatusChip } from "@/components/status-chip";

type Decision = "approve_pilot" | "validate_locally" | "reject";
interface Entry {
  decision: Decision;
  verdict_at_signoff: "ready" | "validate" | "not_ready";
  budget: number;
  note: string | null;
  role: string;
  created_at: string;
}

const DECISIONS: [Decision, string, string][] = [
  ["approve_pilot", "Approve pilot", "Setujui pilot"],
  ["validate_locally", "Request local validation", "Minta validasi lokal"],
  ["reject", "Reject", "Tolak"],
];
const MAX = 500;
const noop = () => () => {};
const roleNow = () => document.cookie.match(/(?:^|; )role=(\w+)/)?.[1] ?? "manager";

/** R-H (03 §3.1): only the Manager role decides; every role sees the last 5 decisions for this configuration. */
export function Signoff({ configKey, budget }: { configKey: string; budget: number }) {
  const { lang } = useLang();
  const role = useSyncExternalStore(noop, roleNow, () => "manager");
  const [rows, setRows] = useState<Entry[]>([]);
  const [rev, setRev] = useState(0);
  const [note, setNote] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let dead = false;
    api<Entry[]>(`/signoff?config_key=${encodeURIComponent(configKey)}`)
      .then((r) => !dead && setRows(r.slice(0, 5)))
      .catch(() => {});
    return () => {
      dead = true;
    };
  }, [configKey, rev]);

  const send = async (decision: Decision) => {
    setBusy(true);
    setErr(null);
    try {
      await api("/signoff", { method: "POST", body: JSON.stringify({ config_key: configKey, budget, decision, note: note.trim() || null }) });
      setNote("");
      setRev((n) => n + 1);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : t("Something went wrong. Try again.", "Ada yang salah. Coba lagi."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section data-tour="signoff" data-testid="signoff" aria-label={t("Sign-off", "Sign-off")} className="flex flex-col gap-3 rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5">
      <h2 className="m-0 flex flex-wrap items-center gap-2 text-lg font-semibold">
        {t("Sign-off", "Sign-off")}
        <SourceTag kind="demo" />
      </h2>
      {role === "manager" ? (
        <div className="no-print flex flex-col gap-2">
          <label className="flex flex-col gap-1">
            <span className="text-[12.5px] font-medium text-ink-3">{t("Note (optional)", "Catatan (opsional)")}</span>
            <textarea
              value={note}
              maxLength={MAX}
              rows={3}
              onChange={(e) => setNote(e.target.value)}
              className="rounded-ctl border border-line-2 bg-panel p-2 text-sm text-ink"
            />
          </label>
          <span className="num text-[12.5px] text-ink-3" aria-live="polite">
            {fmt(note.length, { digits: 0, lang })} / {MAX}
          </span>
          <div className="flex flex-wrap gap-2">
            {DECISIONS.map(([d, en, id]) => (
              <button
                key={d}
                type="button"
                disabled={busy}
                onClick={() => void send(d)}
                className="inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 px-3 text-[12.5px] font-semibold disabled:opacity-50 md:min-h-8"
              >
                {t(en, id)}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <p className="m-0 text-sm text-ink-2">{t("Only the Manager decides. You can read the history.", "Hanya Manager yang memutuskan. Anda dapat membaca riwayat.")}</p>
      )}
      {err && (
        <p role="alert" className="m-0 text-sm font-semibold text-fail-ink">
          {err}
        </p>
      )}
      {rows.length === 0 ? (
        <p className="m-0 text-sm text-ink-3">{t("No decision yet for this configuration.", "Belum ada keputusan untuk konfigurasi ini.")}</p>
      ) : (
        <ul data-testid="signoff-history" className="m-0 flex list-none flex-col gap-2 p-0">
          {rows.map((r, i) => {
            const d = DECISIONS.find((x) => x[0] === r.decision);
            return (
              <li key={i} className="flex flex-col gap-1 border-t border-line pt-2 text-sm">
                <span className="flex flex-wrap items-center gap-2">
                  <strong>{d ? t(d[1], d[2]) : r.decision}</strong>
                  <StatusChip status={r.verdict_at_signoff} />
                  <span className="num text-[12.5px] text-ink-3">
                    {r.role} · {t("budget", "anggaran")} {fmt(r.budget, { digits: 0, lang })} · {r.created_at.replace("T", " ").slice(0, 16)}
                  </span>
                </span>
                {r.note && <span className="text-ink-2">{r.note}</span>}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
