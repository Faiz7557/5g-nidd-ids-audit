"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { t } from "@/lib/i18n";
import { TOUR, type TourStep } from "./tour-steps";

const SEEN = "nidd-tour-seen";
/** Window event that (re)starts the tour for the current page, e.g. from a nav item. */
export const TOUR_EVENT = "nidd:tour";

const find = (s: TourStep) => (s.target ? document.querySelector<HTMLElement>(`[data-tour="${s.target}"]`) : null);
const usable = (s: TourStep) => !s.target || !!find(s);

export function Tour() {
  const path = usePathname();
  const steps = TOUR[path];
  const [i, setI] = useState<number | null>(null);
  const [rect, setRect] = useState<DOMRect | null>(null);
  const card = useRef<HTMLDivElement>(null);
  const prev = useRef<HTMLElement | null>(null);

  const close = useCallback(() => {
    try {
      localStorage.setItem(SEEN, "1");
    } catch {}
    setI(null);
    prev.current?.focus?.();
  }, []);

  const start = useCallback(() => {
    prev.current = document.activeElement as HTMLElement | null;
    setI(steps?.findIndex(usable) ?? -1);
  }, [steps]);

  // Auto-run once per device. Automation (webdriver) only opts in with ?tour=1; ?tour=0 always opts out.
  useEffect(() => {
    setI(null); // eslint-disable-line react-hooks/set-state-in-effect
    if (!steps) return;
    const q = new URLSearchParams(location.search).get("tour");
    if (q === "0" || (navigator.webdriver && q !== "1")) return;
    let seen = false;
    try {
      seen = !!localStorage.getItem(SEEN);
    } catch {}
    if (seen) return;
    const id = setTimeout(() => {
      if (steps.some(usable)) start();
    }, 600);
    return () => clearTimeout(id);
  }, [path, steps, start]);

  useEffect(() => {
    addEventListener(TOUR_EVENT, start);
    return () => removeEventListener(TOUR_EVENT, start);
  }, [start]);

  const step = steps && i !== null && i >= 0 ? steps[i] : null;

  // Track the target and move focus into the dialog.
  useEffect(() => {
    if (!step) return;
    const el = find(step);
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    el?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    const upd = () => setRect(el ? el.getBoundingClientRect() : null);
    upd();
    addEventListener("resize", upd);
    addEventListener("scroll", upd, true);
    card.current?.focus();
    return () => {
      removeEventListener("resize", upd);
      removeEventListener("scroll", upd, true);
    };
  }, [step]);

  if (!steps || !step || i === null) return null;

  const go = (d: 1 | -1) => {
    let j = i + d;
    while (j >= 0 && j < steps.length && !usable(steps[j])) j += d;
    if (j >= steps.length) close();
    else if (j >= 0) setI(j);
  };
  const hasPrev = steps.slice(0, i).some(usable);
  const last = !steps.slice(i + 1).some(usable);
  const total = steps.filter(usable).length;
  const n = steps.slice(0, i + 1).filter(usable).length;

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") close();
    if (e.key === "Tab") {
      const f = [...card.current!.querySelectorAll<HTMLElement>("button")];
      const a = document.activeElement;
      const wrap = e.shiftKey ? a === f[0] || a === card.current : a === f.at(-1);
      if (wrap) {
        e.preventDefault();
        (e.shiftKey ? f.at(-1)! : f[0]).focus();
      }
    }
  };
  const btn = "min-h-11 rounded-full border border-line px-4 text-sm font-medium";

  return (
    <>
      {rect && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed z-[60] rounded-card"
          style={{ top: rect.top - 6, left: rect.left - 6, width: rect.width + 12, height: rect.height + 12, boxShadow: "0 0 0 9999px rgb(0 0 0 / 0.45), 0 0 0 2px var(--signal)" }}
        />
      )}
      {!rect && <div aria-hidden="true" className="fixed inset-0 z-[60] bg-black/45" />}
      <div
        ref={card}
        role="dialog"
        aria-modal="true"
        aria-label={t("Guided tour", "Tur terpandu")}
        tabIndex={-1}
        onKeyDown={onKey}
        className="fixed inset-x-3 bottom-20 z-[61] mx-auto flex max-w-md flex-col gap-3 rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) outline-none md:bottom-6"
      >
        <p className="text-sm text-ink">{t(step.en, step.id)}</p>
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-ink-3" aria-live="polite">
            {n} / {total}
          </span>
          <div className="flex gap-2">
            <button type="button" className={`${btn} text-ink-3`} onClick={close}>
              {t("Skip", "Lewati")}
            </button>
            {hasPrev && (
              <button type="button" className={btn} onClick={() => go(-1)}>
                {t("Back", "Kembali")}
              </button>
            )}
            <button type="button" className={`${btn} bg-signal text-white`} onClick={() => (last ? close() : go(1))}>
              {last ? t("Done", "Selesai") : t("Next", "Lanjut")}
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
