"use client";
import { createContext, useContext, useEffect, useMemo, useRef, useState, type KeyboardEvent, type ReactNode, type RefObject } from "react";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";
import type { Cfg } from "@/lib/cfg";

/** What the current page tells the assistant (05 §4.7). The server rebuilds the facts from these ids. */
export interface AskCtx {
  page: "readiness" | "illusion" | "trust" | "replay" | "evidence" | "check" | "model";
  cfg?: Cfg;
  run_key?: string;
  check_id?: string;
  model_id?: string;
}

interface Shared {
  ctxRef: RefObject<AskCtx | null>;
  open: boolean;
  setOpen: (v: boolean) => void;
  searchOpen: boolean;
  setSearchOpen: (v: boolean) => void;
}

const Ctx = createContext<Shared | null>(null);

export function AskProvider({ children }: { children: ReactNode }) {
  const ctxRef = useRef<AskCtx | null>(null);
  const [open, setOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const value = useMemo(() => ({ ctxRef, open, setOpen, searchOpen, setSearchOpen }), [open, searchOpen]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAsk() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAsk outside AskProvider");
  return v;
}

/** Mounted by each page: `<AskContext value={{ page: "trust" }} />`. Renders nothing. */
export function AskContext({ value }: { value: AskCtx }) {
  const { ctxRef } = useAsk();
  const k = JSON.stringify(value);
  useEffect(() => {
    const v = JSON.parse(k) as AskCtx;
    ctxRef.current = v;
    return () => {
      if (ctxRef.current === v) ctxRef.current = null;
    };
  }, [ctxRef, k]);
  return null;
}

const FALLBACK: [string, AskCtx["page"]][] = [
  ["/readiness", "readiness"],
  ["/replay", "replay"],
  ["/check", "check"],
  ["/illusion", "illusion"],
  ["/trust", "trust"],
  ["/evidence", "evidence"],
  ["/models", "model"],
];

interface Answer {
  answer: string;
  source: "openai" | "template";
  reason: string | null;
  facts: string[];
}
interface Turn {
  q: string | null;
  a?: Answer;
  err?: string;
}

const FOCUSABLE = "button:not([disabled]), input, textarea, [href], [tabindex]:not([tabindex='-1'])";

export function AskPanel() {
  const { ctxRef, open, setOpen } = useAsk();
  const { lang } = useLang();
  const path = usePathname();
  const [turns, setTurns] = useState<Turn[]>([]); // session history, memory only
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const box = useRef<HTMLElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const opener = useRef<Element | null>(null);

  useEffect(() => {
    if (!open) return;
    opener.current = document.activeElement;
    input.current?.focus();
    return () => {
      (opener.current as HTMLElement | null)?.focus?.();
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const k = (e: globalThis.KeyboardEvent) => e.key === "Escape" && setOpen(false); // window-level: focus may sit on a disabled button
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, [open, setOpen]);

  useEffect(() => {
    box.current?.querySelector("[data-last]")?.scrollIntoView?.({ block: "nearest" });
  }, [turns]);

  async function ask(question: string | null) {
    if (busy) return;
    const page = ctxRef.current?.page ?? FALLBACK.find(([p]) => path.startsWith(p))?.[1] ?? "illusion";
    const c = ctxRef.current?.cfg;
    const body = {
      page,
      cfg: c && { model: c.model, feat: c.feat, data: c.data, train_bs: c.train_bs, target: c.target },
      run_key: ctxRef.current?.run_key,
      check_id: ctxRef.current?.check_id,
      model_id: ctxRef.current?.model_id,
      question: question ?? undefined,
      lang,
    };
    setBusy(true);
    setQ("");
    const i = turns.length;
    setTurns((h) => [...h, { q: question }]);
    let turn: Turn;
    try {
      turn = { q: question, a: await api<Answer>("/ai/ask", { method: "POST", body: JSON.stringify(body) }) };
    } catch (e) {
      turn = { q: question, err: e instanceof ApiError && e.status !== 0 ? e.message : t("The assistant is unreachable. Try again soon.", "Asisten belum terjangkau. Coba lagi sebentar.") };
    }
    setTurns((h) => h.map((x, j) => (j === i ? turn : x)));
    setBusy(false);
  }

  function onKey(e: KeyboardEvent) {
    if (e.key !== "Tab" || !window.matchMedia("(max-width: 767px)").matches) return; // focus lock on phones only
    const f = [...(box.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? [])];
    if (!f.length) return;
    const end = e.shiftKey ? f[0] : f[f.length - 1];
    if (document.activeElement === end) {
      e.preventDefault();
      (e.shiftKey ? f[f.length - 1] : f[0]).focus();
    }
  }

  return (
    <aside
      ref={box}
      aria-label={t("Ask about this page", "Tanya tentang halaman ini")}
      data-testid="ask-panel"
      onKeyDown={onKey}
      className={`${open ? "flex" : "hidden"} fixed inset-0 z-50 flex-col gap-3 border-line bg-rail p-4 md:inset-y-0 md:left-auto md:right-0 md:w-[400px] md:border-l md:shadow-(--shadow-float)`}
    >
      <header className="flex items-center justify-between">
        <h2 className="m-0 text-base font-semibold text-ink">{t("Ask", "Tanya")}</h2>
        <button type="button" aria-label={t("Close", "Tutup")} onClick={() => setOpen(false)} className="grid h-11 w-11 place-items-center rounded-ctl md:h-8 md:w-8">
          <X size={18} aria-hidden="true" />
        </button>
      </header>
      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto" aria-live="polite">
        {turns.length === 0 && (
          <p className="m-0 text-[13px] text-ink-3">
            {t("Answers use only the numbers on this page. Without an OpenAI key you get a fixed template.", "Jawaban hanya memakai angka di halaman ini. Tanpa kunci OpenAI, Anda mendapat templat tetap.")}
          </p>
        )}
        {turns.map((x, i) => (
          <div key={i} data-last={i === turns.length - 1 ? "" : undefined} className="flex flex-col gap-2">
            {x.q && <p className="m-0 self-end rounded-card bg-panel-2 px-3 py-2 text-[13px] text-ink">{x.q}</p>}
            {x.a ? (
              <div data-testid="ask-answer" className="rounded-card border border-line bg-panel p-3 text-[13.5px] leading-relaxed text-ink">
                <p className="m-0 mb-2 text-[11.5px] font-semibold uppercase tracking-wide text-ink-3" data-testid="ask-source">
                  {x.a.source === "openai" ? "OpenAI" : "Template"}
                </p>
                <p className="m-0 whitespace-pre-wrap">{x.a.answer}</p>
                {x.a.facts.length > 0 && (
                  <p className="m-0 mt-2 text-[12px] text-ink-3" data-testid="ask-facts">
                    {t("Based on", "Berdasarkan")}: {x.a.facts.join(", ")}
                  </p>
                )}
              </div>
            ) : x.err ? (
              <p role="alert" className="m-0 text-[13px] text-fail-ink">
                {x.err}
              </p>
            ) : (
              <p className="m-0 text-[13px] text-ink-3">{t("Thinking…", "Sedang menjawab…")}</p>
            )}
          </div>
        ))}
      </div>
      <button type="button" disabled={busy} onClick={() => ask(null)} className="h-11 rounded-ctl border border-line-2 px-3 text-[13px] font-semibold text-ink md:h-9">
        {t("Explain this page", "Jelaskan halaman ini")}
      </button>
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (q.trim()) ask(q.trim());
        }}
      >
        <input
          ref={input}
          value={q}
          maxLength={500}
          onChange={(e) => setQ(e.target.value)}
          aria-label={t("Your question", "Pertanyaan Anda")}
          placeholder={t("Ask about the numbers here", "Tanya soal angka di sini")}
          className="h-11 min-w-0 flex-1 rounded-ctl border border-line-2 bg-panel px-3 text-[13px] text-ink md:h-9"
        />
        <button type="submit" disabled={busy || !q.trim()} className="h-11 rounded-ctl bg-ink px-3 text-[13px] font-semibold text-ground md:h-9">
          {t("Send", "Kirim")}
        </button>
      </form>
    </aside>
  );
}
