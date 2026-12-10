"use client";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, X } from "lucide-react";
import { t, useLang } from "@/lib/i18n";
import { useSidebar } from "./sidebar-context";
import { CROSS_PAGE_TOUR, type TourStep } from "./tour-steps";

const ACTIVE_KEY = "nidd-tour-step";
/** Window event that starts the cross-page tour on demand (e.g. from the Tour button or Alt+T). */
export const TOUR_EVENT = "nidd:tour";

const findTarget = (s: TourStep) => (s.target ? document.querySelector<HTMLElement>(`[data-tour="${s.target}"]`) : null);

const vpSub = (cb: () => void) => {
  addEventListener("resize", cb);
  return () => removeEventListener("resize", cb);
};

function useViewport() {
  const raw = useSyncExternalStore(
    vpSub,
    () => `${window.innerWidth}x${window.innerHeight}`,
    () => "1440x900",
  );
  const [w, h] = raw.split("x").map(Number);
  return { vw: w || 1440, vh: h || 900 };
}

function computePopoverStyle(rect: DOMRect | null, vw: number, vh: number, inSidebar?: boolean): React.CSSProperties {
  if (!rect) {
    return {
      top: "50%",
      left: "50%",
      transform: "translate(-50%, -50%)",
      width: "min(calc(100vw - 24px), 420px)",
    };
  }
  const pad = 16;
  const cardW = Math.min(392, vw - 24);
  const estH = 248;

  // On phones / narrow viewports, dock cleanly away from the highlighted element
  if (vw < 768) {
    const placeTop = rect.bottom > vh * 0.65 && rect.top > estH + 64;
    return placeTop
      ? { top: 64, left: 12, right: 12, width: "auto", maxWidth: 420, margin: "0 auto" }
      : { bottom: 16, left: 12, right: 12, width: "auto", maxWidth: 420, margin: "0 auto" };
  }

  const gap = 18;
  const clampX = (x: number) => Math.max(pad, Math.min(x, vw - cardW - pad));
  const clampY = (y: number) => Math.max(pad, Math.min(y, vh - estH - pad));

  const fitsRight = rect.right + gap + cardW <= vw - pad;
  const fitsLeft = rect.left - gap - cardW >= pad;
  const fitsBottom = rect.bottom + gap + estH <= vh - pad;
  const fitsTop = rect.top - gap - estH >= pad;

  if (inSidebar && fitsRight) {
    return { top: clampY(rect.top), left: rect.right + gap, width: cardW };
  }
  if (fitsBottom) {
    return { top: rect.bottom + gap, left: clampX(rect.left), width: cardW };
  }
  if (fitsTop) {
    return { top: Math.max(pad, rect.top - gap - estH), left: clampX(rect.left), width: cardW };
  }
  if (fitsRight) {
    return { top: clampY(rect.top), left: rect.right + gap, width: cardW };
  }
  if (fitsLeft) {
    return { top: clampY(rect.top), left: rect.left - gap - cardW, width: cardW };
  }
  return { bottom: pad, right: pad, width: cardW };
}

export function Tour() {
  const { lang } = useLang();
  const path = usePathname();
  const router = useRouter();
  const { ensureOpen, closeMobile } = useSidebar();
  const { vw, vh } = useViewport();

  const [idx, setIdx] = useState<number | null>(null);
  const [rect, setRect] = useState<DOMRect | null>(null);
  const [morph, setMorph] = useState(true);
  const card = useRef<HTMLDivElement>(null);
  const prevFocus = useRef<HTMLElement | null>(null);

  const step = idx !== null && idx >= 0 && idx < CROSS_PAGE_TOUR.length ? CROSS_PAGE_TOUR[idx] : null;

  const close = useCallback(() => {
    try {
      sessionStorage.removeItem(ACTIVE_KEY);
    } catch {}
    setIdx(null);
    setRect(null);
    prevFocus.current?.focus?.();
  }, []);

  const startAt = useCallback((startIndex = 0) => {
    prevFocus.current = document.activeElement as HTMLElement | null;
    try {
      sessionStorage.setItem(ACTIVE_KEY, String(startIndex));
    } catch {}
    setIdx(startIndex);
  }, []);

  const goTo = useCallback((next: number) => {
    if (next < 0) return;
    if (next >= CROSS_PAGE_TOUR.length) {
      close();
      return;
    }
    try {
      sessionStorage.setItem(ACTIVE_KEY, String(next));
    } catch {}
    setMorph(true);
    setIdx(next);
  }, [close]);

  // Start ONLY on explicit demand: ?tour=start / ?tour=1 OR active session resume across page reload.
  useEffect(() => {
    const sp = new URLSearchParams(window.location.search);
    const q = sp.get("tour");
    if (q === "start" || q === "1") {
      sp.delete("tour");
      const cleanUrl = `${window.location.pathname}${sp.size ? `?${sp}` : ""}${window.location.hash}`;
      window.history.replaceState(null, "", cleanUrl);
      const id = setTimeout(() => startAt(0), 120);
      return () => clearTimeout(id);
    }
    try {
      const saved = sessionStorage.getItem(ACTIVE_KEY);
      if (saved !== null) {
        const n = Number(saved);
        if (Number.isInteger(n) && n >= 0 && n < CROSS_PAGE_TOUR.length) {
          const id = setTimeout(() => setIdx(n), 80);
          return () => clearTimeout(id);
        }
      }
    } catch {}
  }, [path, startAt]);

  // Listen for on-demand Tour button / Alt+T shortcut
  useEffect(() => {
    const onStart = () => startAt(0);
    addEventListener(TOUR_EVENT, onStart);
    return () => removeEventListener(TOUR_EVENT, onStart);
  }, [startAt]);

  // Cross-page navigation + waiting for target element + smooth rect tracking
  useEffect(() => {
    if (!step) return;
    if (step.route !== path) {
      const id = setTimeout(() => {
        setRect(null);
        router.push(step.route);
      }, 0);
      return () => clearTimeout(id);
    }

    if (step.inSidebar) ensureOpen();
    else if (window.innerWidth < 1024) closeMobile();

    if (!step.target) {
      const id = setTimeout(() => {
        setRect(null);
        card.current?.focus();
      }, 60);
      return () => clearTimeout(id);
    }

    let cancelled = false;
    let rafId = 0;
    let scrollTimer = 0;
    let settleEnd = 0;
    let attached = false;

    const readRect = () => {
      const el = findTarget(step);
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 ? r : null;
    };

    const track = () => {
      if (cancelled) return;
      const r = readRect();
      if (r) setRect(r);
      if (performance.now() < settleEnd) rafId = requestAnimationFrame(track);
    };

    const attach = () => {
      if (attached || cancelled) return false;
      const el = findTarget(step);
      if (!el) return false;
      const initialRect = el.getBoundingClientRect();
      if (initialRect.width === 0 && initialRect.height === 0) return false;
      attached = true;

      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      el.scrollIntoView({ block: "center", inline: "nearest", behavior: reduce ? "auto" : "smooth" });
      setMorph(true);
      setRect(initialRect);

      settleEnd = performance.now() + 550;
      rafId = requestAnimationFrame(track);
      scrollTimer = window.setTimeout(() => setMorph(false), 380);
      card.current?.focus({ preventScroll: true });
      return true;
    };

    const mo = new MutationObserver(() => {
      if (!attached) attach();
    });
    mo.observe(document.body, { childList: true, subtree: true });

    const poll = window.setInterval(() => {
      if (attached) clearInterval(poll);
      else attach();
    }, 80);

    // Wait slightly for sidebar drawer transition if needed
    const initTimer = window.setTimeout(() => attach(), step.inSidebar ? 220 : 40);

    const onSync = () => {
      setMorph(false);
      const r = readRect();
      if (r) setRect(r);
    };
    addEventListener("resize", onSync);
    addEventListener("scroll", onSync, true);

    return () => {
      cancelled = true;
      mo.disconnect();
      clearInterval(poll);
      clearTimeout(initTimer);
      clearTimeout(scrollTimer);
      cancelAnimationFrame(rafId);
      removeEventListener("resize", onSync);
      removeEventListener("scroll", onSync, true);
    };
  }, [step, path, router, ensureOpen, closeMobile]);

  // Global keyboard shortcuts while tour is active: Esc / S to skip, ArrowLeft / ArrowRight to navigate
  useEffect(() => {
    if (idx === null) return;
    const onWinKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT" || target.isContentEditable)) {
        return;
      }
      if (e.key === "Escape" || (e.key.toLowerCase() === "s" && !e.ctrlKey && !e.metaKey && !e.altKey)) {
        e.preventDefault();
        close();
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        goTo(idx + 1);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        goTo(idx - 1);
      }
    };
    addEventListener("keydown", onWinKey);
    return () => removeEventListener("keydown", onWinKey);
  }, [idx, close, goTo]);

  const popStyle = useMemo(
    () => (step ? computePopoverStyle(rect, vw, vh, step.inSidebar) : {}),
    [rect, step, vh, vw],
  );

  if (!step || idx === null) return null;

  const total = CROSS_PAGE_TOUR.length;
  const isFirst = idx === 0;
  const isLast = idx === total - 1;
  const pct = ((idx + 1) / total) * 100;

  const onCardKey = (e: React.KeyboardEvent) => {
    if (e.key === "Tab") {
      const f = [...(card.current?.querySelectorAll<HTMLElement>("button:not([disabled])") ?? [])];
      if (!f.length) return;
      const a = document.activeElement;
      const wrap = e.shiftKey ? a === f[0] || a === card.current : a === f.at(-1);
      if (wrap) {
        e.preventDefault();
        (e.shiftKey ? f.at(-1)! : f[0]).focus();
      }
    }
  };

  return (
    <>
      {rect ? (
        <div
          aria-hidden="true"
          data-testid="tour-spotlight"
          className="pointer-events-none fixed z-[70] rounded-card"
          style={{
            top: rect.top - 6,
            left: rect.left - 6,
            width: rect.width + 12,
            height: rect.height + 12,
            boxShadow: "0 0 0 9999px rgb(10 15 24 / 0.56), 0 0 0 2px var(--signal), 0 0 0 6px rgb(11 114 133 / 0.22)",
            transition: morph
              ? "top 320ms cubic-bezier(0.22, 1, 0.36, 1), left 320ms cubic-bezier(0.22, 1, 0.36, 1), width 320ms cubic-bezier(0.22, 1, 0.36, 1), height 320ms cubic-bezier(0.22, 1, 0.36, 1)"
              : "none",
          }}
        />
      ) : (
        <div aria-hidden="true" className="fixed inset-0 z-[70] bg-[#0a0f18]/55 transition-opacity duration-300" />
      )}

      <div
        ref={card}
        role="dialog"
        aria-modal="true"
        aria-label={t("Guided tour", "Tur terpandu")}
        data-testid="tour-dialog"
        tabIndex={-1}
        onKeyDown={onCardKey}
        style={{
          ...popStyle,
          transition: "top 280ms cubic-bezier(0.22, 1, 0.36, 1), left 280ms cubic-bezier(0.22, 1, 0.36, 1)",
        }}
        className="fixed z-[71] flex flex-col overflow-hidden rounded-card border border-line bg-panel shadow-(--shadow-float) outline-none"
      >
        <div className="h-1 w-full bg-rail">
          <div className="h-full bg-signal transition-[width] duration-300 ease-out" style={{ width: `${pct}%` }} />
        </div>

        <div key={step.key} className="flex flex-col gap-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="rounded-ctl bg-signal-soft px-2 py-0.5 text-[11px] font-semibold text-signal">
                {step.category[lang]}
              </span>
              <span className="num text-[12px] font-medium text-ink-3" aria-live="polite">
                {idx + 1} / {total}
              </span>
            </div>
            <button
              type="button"
              aria-label={t("Skip tour", "Lewati tur")}
              title={t("Skip (Esc or S)", "Lewati (Esc atau S)")}
              onClick={close}
              className="inline-flex min-h-[44px] min-w-[44px] cursor-pointer items-center justify-center rounded-ctl text-ink-3 transition-colors hover:bg-rail hover:text-ink md:min-h-7 md:min-w-7"
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>

          <div className="flex flex-col gap-1">
            <h2 className="m-0 text-[15px] font-semibold tracking-[-0.01em] text-ink">{step.title[lang]}</h2>
            <p className="m-0 text-[13px] leading-relaxed text-ink-2">{step[lang]}</p>
          </div>

          <div className="hidden items-center gap-1 md:flex" aria-label={t("Tour steps", "Langkah tur")}>
            {CROSS_PAGE_TOUR.map((s, k) => (
              <button
                key={s.key}
                type="button"
                aria-label={`${k + 1}. ${s.title[lang]}`}
                aria-current={k === idx ? "step" : undefined}
                onClick={() => goTo(k)}
                className={`h-1.5 cursor-pointer rounded-full border-0 p-0 transition-all ${
                  k === idx ? "w-5 bg-signal" : k < idx ? "w-2 bg-signal/45 hover:bg-signal/70" : "w-2 bg-line-2 hover:bg-ink-3"
                }`}
              />
            ))}
          </div>

          <div className="flex items-center justify-between gap-2 pt-1">
            <button
              type="button"
              onClick={close}
              className="inline-flex min-h-[44px] cursor-pointer items-center rounded-ctl px-2.5 text-[12.5px] font-medium text-ink-3 transition-colors hover:bg-rail hover:text-ink md:min-h-8"
            >
              {t("Skip", "Lewati")}
            </button>

            <div className="flex items-center gap-1.5">
              {!isFirst && (
                <button
                  type="button"
                  onClick={() => goTo(idx - 1)}
                  className="inline-flex min-h-[44px] cursor-pointer items-center gap-1 rounded-ctl border border-line-2 bg-panel px-3 text-[12.5px] font-semibold text-ink transition-colors hover:bg-panel-2 md:min-h-8"
                >
                  <ArrowLeft size={13} aria-hidden="true" />
                  {t("Back", "Kembali")}
                </button>
              )}
              <button
                type="button"
                onClick={() => goTo(idx + 1)}
                className="inline-flex min-h-[44px] cursor-pointer items-center gap-1 rounded-ctl bg-ink px-3.5 text-[12.5px] font-semibold text-ground transition-opacity hover:opacity-90 md:min-h-8"
              >
                {isLast ? t("Done", "Selesai") : t("Next", "Lanjut")}
                {!isLast && <ArrowRight size={13} aria-hidden="true" />}
              </button>
            </div>
          </div>

          <div className="hidden items-center justify-between border-t border-line pt-2 text-[11px] text-ink-3 md:flex">
            <span>
              <kbd className="rounded border border-line bg-rail px-1">←</kbd>{" "}
              <kbd className="rounded border border-line bg-rail px-1">→</kbd>{" "}
              {t("Navigate", "Navigasi")}
            </span>
            <span>
              <kbd className="rounded border border-line bg-rail px-1">S</kbd> /{" "}
              <kbd className="rounded border border-line bg-rail px-1">Esc</kbd>{" "}
              {t("Skip tour", "Lewati tur")}
            </span>
          </div>
        </div>
      </div>
    </>
  );
}
