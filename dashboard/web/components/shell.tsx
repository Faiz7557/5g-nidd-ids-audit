"use client";
/*
 * Nav bar styling (.gf-nav, .gf-logo, .gf-links, .gf-cur, .gf-pill) and the staggered
 * nav entrance are adapted from the Glyph Fan Motion template.
 *
 * MIT License
 *
 * Copyright (c) 2026 Kedhareswer Naidu
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
import { Fragment, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, WifiOff, X } from "lucide-react";
import { BRAND, REPO_URL } from "@/lib/brand";
import { t, useLang } from "@/lib/i18n";
import { AskPanel, AskProvider, useAsk } from "./ask-panel";
import { Pill } from "./pill";
import { Search } from "./search";
import { StatusChip } from "./status-chip";
import { TOUR_EVENT } from "./tour";
import { WakeBanner } from "./wake-banner";

const onlineSub = (cb: () => void) => {
  addEventListener("online", cb);
  addEventListener("offline", cb);
  return () => {
    removeEventListener("online", cb);
    removeEventListener("offline", cb);
  };
};
const useOnline = () => useSyncExternalStore(onlineSub, () => navigator.onLine, () => true);

/** localStorage key the Kesiapan page (Task 14) writes: JSON {verdict, model, q}. */
export const LAST_VERDICT_KEY = "nidd.lastVerdict";
type Last = { verdict: "ready" | "validate" | "not_ready"; model: string; q: string };

const LINKS = [
  { href: "/", en: "Readiness", id: "Kesiapan" },
  { href: "/illusion", en: "99% illusion", id: "Ilusi 99%" },
  { href: "/trust", en: "Data trust", id: "Data Trust" },
  { href: "/evidence", en: "Evidence", id: "Bukti" },
  { href: "/replay", en: "Replay", id: "Replay" },
  { href: "/check", en: "Check data", id: "Cek data" },
];
const TABS = [LINKS[0], LINKS[4], LINKS[5]];

const VERDICT = {
  ready: { en: "Ready", id: "Siap" },
  validate: { en: "Validate first", id: "Validasi dulu" },
  not_ready: { en: "Not ready", id: "Tidak siap" },
} as const;

const ROLES = ["manager", "analyst", "operator"] as const;

function RoleSelect() {
  const [role, setRole] = useState("manager");
  useEffect(() => {
    const m = document.cookie.match(/(?:^|; )role=(\w+)/);
    if (m) setRole(m[1]); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);
  return (
    <label className="gf-role">
      <span className="sr-only">{t("Demo role", "Peran demo")}</span>
      <select
        value={role}
        onChange={(e) => {
          setRole(e.target.value);
          document.cookie = `role=${e.target.value}; path=/; max-age=31536000; samesite=lax`;
          location.reload(); // role changes what the server renders
        }}
      >
        {ROLES.map((r) => (
          <option key={r} value={r}>
            {r === "manager" ? "Network Manager" : r === "analyst" ? "Analyst" : "NOC Operator"}
          </option>
        ))}
      </select>
    </label>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  return (
    <AskProvider>
      <ShellInner>{children}</ShellInner>
    </AskProvider>
  );
}

function ShellInner({ children }: { children: ReactNode }) {
  const { lang, setLang } = useLang();
  const { setOpen, searchOpen, setSearchOpen } = useAsk();
  const path = usePathname();
  const nav = useRef<HTMLElement>(null);
  const [more, setMore] = useState(false);
  const [last, setLast] = useState<Last | null>(null);
  const online = useOnline();

  // Staggered entrance (04 §8): 60 ms apart, once per load.
  useEffect(() => {
    const els = nav.current?.querySelectorAll<HTMLElement>("[data-n]") ?? [];
    const timers = [...els].map((el, i) => setTimeout(() => el.classList.add("gf-on"), 60 * i));
    return () => timers.forEach(clearTimeout);
  }, []);

  useEffect(() => {
    try {
      const v = JSON.parse(localStorage.getItem(LAST_VERDICT_KEY) ?? "null");
      if (v?.verdict in VERDICT) setLast(v); // eslint-disable-line react-hooks/set-state-in-effect
    } catch {
      /* no stored verdict */
    }
  }, [path]);

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen(true);
      }
    };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, [setSearchOpen]);

  useEffect(() => setMore(false), [path]); // eslint-disable-line react-hooks/set-state-in-effect

  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  const lv = last && VERDICT[last.verdict];

  return (
    <>
      <header className="gf-head">
        <nav className="gf-nav" aria-label={t("Main", "Utama")} ref={nav}>
          <Link className="gf-logo" href="/" data-n="0" aria-label={`${BRAND}, ${t("home", "beranda")}`}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--signal)" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M8 6.5c2.2-2 5.8-2 8 0M5.5 4c3.6-3.4 9.4-3.4 13 0" />
              <path d="M6 21V10M18 21V10M4 10h16" />
            </svg>
            <span>{BRAND}</span>
          </Link>
          <div className="gf-links">
            {LINKS.map((l, i) => (
              <Link key={l.href} data-n={i + 1} href={l.href} className={active(l.href) ? "gf-cur" : ""} aria-current={active(l.href) ? "page" : undefined}>
                {lang === "en" ? l.en : l.id}
              </Link>
            ))}
          </div>
          <div className="gf-right">
            {!online && (
              <span role="status" data-testid="offline-chip" className="inline-flex min-h-8 items-center gap-1 rounded-full border border-line bg-panel px-3 text-[12.5px] font-semibold text-ink">
                <WifiOff size={14} aria-hidden="true" />
                {t("Offline", "Offline")}
              </span>
            )}
            {lv && last && (
              <Link className="hidden no-underline lg:inline-flex" href={`/?${last.q}`} data-n="7" data-testid="last-verdict">
                <StatusChip status={last.verdict} label={`${lang === "en" ? lv.en : lv.id} · ${last.model.toUpperCase()}`} />
              </Link>
            )}
            <div className="gf-lang" role="group" aria-label={t("Language", "Bahasa")} data-n="8">
              {(["id", "en"] as const).map((l) => (
                <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)}>
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
            <span className="gf-desk" data-n="9">
              <RoleSelect />
            </span>
            <span data-n="10" data-tour="ask">
              <Pill onClick={() => setOpen(true)}>{t("Ask", "Tanya")}</Pill>
            </span>
            <button type="button" className="gf-menu-btn" data-n="11" aria-expanded={more} onClick={() => setMore(!more)}>
              <Menu size={16} aria-hidden="true" /> {t("Menu", "Menu")}
            </button>
          </div>
        </nav>
        {more && (
          <div className="gf-panel" style={{ position: "fixed" }} role="dialog" aria-label={t("Menu", "Menu")}>
            <button type="button" className="gf-panel-x" aria-label={t("Close", "Tutup")} onClick={() => setMore(false)}>
              <X size={18} aria-hidden="true" />
            </button>
            {LINKS.map((l) => (
              <Link key={l.href} href={l.href} className={active(l.href) ? "gf-cur" : ""}>
                {lang === "en" ? l.en : l.id}
              </Link>
            ))}
            <button
              type="button"
              data-testid="tour-menu"
              className="flex min-h-11 items-center px-2 text-left text-ink-3"
              onClick={() => {
                setMore(false);
                dispatchEvent(new Event(TOUR_EVENT));
              }}
            >
              {t("Page tour", "Tur halaman")}
            </button>
            <RoleSelect />
          </div>
        )}
      </header>
      <AskPanel />
      <Search open={searchOpen} onClose={() => setSearchOpen(false)} pages={LINKS} />
      <WakeBanner />
      <main className="gf-main">
        <Fragment key={lang}>{children}</Fragment>
      </main>
      <footer className="gf-foot">
        <p>
          {t(
            // source: paper/script/kaggle_results/results.jsonl (243 baris = meta.n_runs)
            "Data: 5G-NIDD (Samarakoon et al., 2022), CC BY 4.0 · Results: 243 Kaggle runs · UAS Network Management prototype, Universitas Airlangga",
            "Data: 5G-NIDD (Samarakoon dkk., 2022), CC BY 4.0 · Hasil: 243 run Kaggle · Prototipe UAS Manajemen Jaringan, Universitas Airlangga",
          )}{" "}
          · <a href={REPO_URL}>GitHub</a>
        </p>
      </footer>
      <nav className="gf-bottom" aria-label={t("Quick", "Cepat")}>
        {TABS.map((l) => (
          <Link key={l.href} href={l.href} className={active(l.href) ? "gf-cur" : ""}>
            {lang === "en" ? l.en : l.id}
          </Link>
        ))}
        <button type="button" onClick={() => setMore(!more)} aria-expanded={more}>
          {t("More", "Lainnya")}
        </button>
      </nav>
    </>
  );
}
