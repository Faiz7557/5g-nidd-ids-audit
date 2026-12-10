"use client";
/*
 * Nav bar styling and staggered entrance are adapted from the Glyph Fan Motion template.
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
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Compass,
  Database,
  FileSearch,
  PanelLeftClose,
  PanelLeftOpen,
  Search as SearchIcon,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Upload,
  WifiOff,
  X,
  type LucideIcon,
} from "lucide-react";
import { BRAND, REPO_URL } from "@/lib/brand";
import { t, useLang } from "@/lib/i18n";
import { AskPanel, AskProvider, useAsk } from "./ask-panel";
import { Pill } from "./pill";
import { Search } from "./search";
import { SidebarProvider, useSidebar } from "./sidebar-context";
import { StatusChip } from "./status-chip";
import { TOUR_EVENT, Tour } from "./tour";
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

const lgSub = (cb: () => void) => {
  const mq = matchMedia("(min-width: 1024px)");
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
};
const useIsLg = () => useSyncExternalStore(lgSub, () => matchMedia("(min-width: 1024px)").matches, () => true);

/** localStorage key the Readiness page writes: JSON {verdict, model, q}. */
export const LAST_VERDICT_KEY = "nidd.lastVerdict";
type Last = { verdict: "ready" | "validate" | "not_ready"; model: string; q: string };

type NavLink = { href: string; en: string; id: string; icon: LucideIcon };

const WORKSPACE_LINKS: NavLink[] = [
  { href: "/readiness", en: "Readiness", id: "Kesiapan", icon: ShieldCheck },
  { href: "/trust", en: "Data trust", id: "Data Trust", icon: FileSearch },
  { href: "/evidence", en: "Evidence", id: "Bukti", icon: Database },
  { href: "/replay", en: "Replay", id: "Replay", icon: Activity },
  { href: "/check", en: "Check data", id: "Cek data", icon: Upload },
];

const STORY_LINK: NavLink = { href: "/", en: "99% illusion", id: "Cerita 99%", icon: Sparkles };
const ALL_PAGES = [...WORKSPACE_LINKS, STORY_LINK];
const TABS = [WORKSPACE_LINKS[0], WORKSPACE_LINKS[3], WORKSPACE_LINKS[4]];

const VERDICT = {
  ready: { en: "Ready", id: "Siap" },
  validate: { en: "Validate first", id: "Validasi dulu" },
  not_ready: { en: "Not ready", id: "Tidak siap" },
} as const;

const ROLES = ["manager", "analyst", "operator"] as const;

function LogoMark() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--signal)" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M8 6.5c2.2-2 5.8-2 8 0M5.5 4c3.6-3.4 9.4-3.4 13 0" />
      <path d="M6 21V10M18 21V10M4 10h16" />
    </svg>
  );
}

function RoleSelect() {
  const [role, setRole] = useState("manager");
  useEffect(() => {
    const m = document.cookie.match(/(?:^|; )role=(\w+)/);
    if (m) setRole(m[1]); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);
  return (
    <label className="gf-role min-w-0 flex-1">
      <span className="sr-only">{t("Demo role", "Peran demo")}</span>
      <select
        value={role}
        onChange={(e) => {
          setRole(e.target.value);
          document.cookie = `role=${e.target.value}; path=/; max-age=31536000; samesite=lax`;
          location.reload();
        }}
        className="w-full"
      >
        {ROLES.map((r) => (
          <option key={r} value={r}>
            {r === "manager" ? "Manager" : r === "analyst" ? "Analyst" : "NOC Operator"}
          </option>
        ))}
      </select>
    </label>
  );
}

function Footer() {
  return (
    <footer className="gf-foot">
      <p className="m-0">
        {t(
          "Data: 5G-NIDD (Samarakoon et al., 2022), CC BY 4.0 · Results: 243 Kaggle runs · UAS Network Management prototype, Universitas Airlangga",
          "Data: 5G-NIDD (Samarakoon dkk., 2022), CC BY 4.0 · Hasil: 243 run Kaggle · Prototipe UAS Manajemen Jaringan, Universitas Airlangga",
        )}{" "}
        · <a href={REPO_URL}>GitHub</a>
      </p>
    </footer>
  );
}

function isEditable(el: EventTarget | null) {
  const t = el as HTMLElement | null;
  return !!t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
}

export function Shell({ children }: { children: ReactNode }) {
  return (
    <AskProvider>
      <SidebarProvider>
        <ShellInner>{children}</ShellInner>
        <Tour />
      </SidebarProvider>
    </AskProvider>
  );
}

function ShellInner({ children }: { children: ReactNode }) {
  const { lang, setLang } = useLang();
  const { open: askOpen, setOpen, searchOpen, setSearchOpen } = useAsk();
  const { setSlotEl, collapsed, setCollapsed, toggleCollapsed, mobileOpen, setMobileOpen, summary } = useSidebar();
  const path = usePathname();
  const router = useRouter();
  const isLanding = path === "/";
  const isLg = useIsLg();
  const nav = useRef<HTMLElement>(null);
  const [last, setLast] = useState<Last | null>(null);
  const online = useOnline();

  // Staggered entrance on landing header (once per load)
  useEffect(() => {
    if (!isLanding) return;
    const els = nav.current?.querySelectorAll<HTMLElement>("[data-n]") ?? [];
    const timers = [...els].map((el, i) => setTimeout(() => el.classList.add("gf-on"), 60 * i));
    return () => timers.forEach(clearTimeout);
  }, [isLanding]);

  useEffect(() => {
    try {
      const v = JSON.parse(localStorage.getItem(LAST_VERDICT_KEY) ?? "null");
      if (v?.verdict in VERDICT) setLast(v); // eslint-disable-line react-hooks/set-state-in-effect
    } catch {
      /* no stored verdict */
    }
  }, [path]);

  // Global keyboard shortcuts: Ctrl+K search, Esc on landing -> /readiness, [ sidebar toggle, Alt+T tour
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen(true);
        return;
      }
      if (isEditable(e.target) || searchOpen || askOpen) return;
      if (isLanding) {
        if (e.key === "Escape") {
          e.preventDefault();
          router.push("/readiness");
        }
        return;
      }
      if (e.key === "[" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        if (isLg) toggleCollapsed();
        else setMobileOpen(!mobileOpen);
      } else if (e.altKey && e.key.toLowerCase() === "t") {
        e.preventDefault();
        dispatchEvent(new Event(TOUR_EVENT));
      }
    };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, [askOpen, isLanding, isLg, mobileOpen, router, searchOpen, setMobileOpen, setSearchOpen, toggleCollapsed]);

  useEffect(() => {
    setMobileOpen(false);
  }, [path, setMobileOpen]);

  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  const currentPage = ALL_PAGES.find((l) => active(l.href)) ?? WORKSPACE_LINKS[0];
  const lv = last && VERDICT[last.verdict];
  const sidebarInert = isLg ? collapsed : !mobileOpen;

  if (isLanding) {
    return (
      <>
        <header className="gf-head">
          <nav className="gf-nav" aria-label={t("Main", "Utama")} ref={nav}>
            <Link className="gf-logo" href="/" data-n="0" aria-label={`${BRAND}, ${t("home", "beranda")}`}>
              <LogoMark />
              <span>{BRAND}</span>
            </Link>
            <div className="gf-right">
              <div className="gf-lang" role="group" aria-label={t("Language", "Bahasa")} data-n="1">
                {(["id", "en"] as const).map((l) => (
                  <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)}>
                    {l.toUpperCase()}
                  </button>
                ))}
              </div>
              <Link
                href="/readiness"
                data-n="2"
                data-testid="landing-skip"
                title={t("Skip intro to dashboard (Esc)", "Lewati pengantar ke dashboard (Esc)")}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-3 text-[12.5px] font-semibold text-ink no-underline transition-colors hover:bg-panel-2 md:min-h-8"
              >
                <span className="hidden sm:inline">{t("Open dashboard", "Langsung ke dashboard")}</span>
                <span className="sm:hidden">{t("Dashboard", "Dashboard")}</span>
                <kbd className="hidden rounded border border-line bg-rail px-1 text-[10px] font-medium text-ink-3 lg:inline">Esc</kbd>
              </Link>
              <span data-n="3">
                <Pill href="/readiness?tour=start" data-testid="landing-tour">
                  {t("Start tour", "Mulai tur")}
                </Pill>
              </span>
            </div>
          </nav>
        </header>
        <AskPanel />
        <Search open={searchOpen} onClose={() => setSearchOpen(false)} pages={ALL_PAGES} />
        <WakeBanner />
        <main className="gf-main-landing">
          <Fragment key={lang}>{children}</Fragment>
        </main>
        <Footer />
      </>
    );
  }

  return (
    <div className="flex min-h-screen bg-ground">
      {mobileOpen && (
        <div
          aria-hidden="true"
          className="fixed inset-0 z-40 bg-black/35 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Unified Left Sidebar (Option S2): navigation + page controls + language/role/tour footer */}
      <aside
        data-sidebar
        data-testid="sidebar"
        aria-label={t("Navigation and controls", "Navigasi dan kontrol")}
        inert={sidebarInert || undefined}
        className={`flex flex-col border-r border-line bg-panel-2 transition-[transform,width,opacity] duration-200 ease-out ${
          mobileOpen
            ? "fixed inset-y-0 left-0 z-50 w-[min(86vw,304px)] translate-x-0 shadow-(--shadow-float)"
            : "fixed inset-y-0 left-0 z-50 w-[min(86vw,304px)] -translate-x-full invisible pointer-events-none"
        } lg:visible lg:pointer-events-auto lg:sticky lg:top-0 lg:z-30 lg:h-screen lg:shrink-0 lg:translate-x-0 lg:shadow-none ${
          collapsed ? "lg:w-0 lg:overflow-hidden lg:border-r-0 lg:opacity-0 lg:pointer-events-none" : "lg:w-[276px] lg:opacity-100"
        }`}
      >
        <div className="flex h-14 shrink-0 items-center justify-between gap-2 border-b border-line px-3.5">
          <Link className="gf-logo text-[18px]" href="/readiness" aria-label={`${BRAND}, ${t("dashboard", "dashboard")}`}>
            <LogoMark />
            <span>{BRAND}</span>
          </Link>
          <button
            type="button"
            data-testid="sidebar-collapse"
            aria-label={isLg ? t("Collapse sidebar", "Lipat sidebar") : t("Close sidebar", "Tutup sidebar")}
            title={isLg ? t("Collapse sidebar ([)", "Lipat sidebar ([)") : t("Close", "Tutup")}
            onClick={() => (isLg ? toggleCollapsed() : setMobileOpen(false))}
            className="inline-flex min-h-[44px] min-w-[44px] cursor-pointer items-center justify-center rounded-ctl text-ink-3 transition-colors hover:bg-panel hover:text-ink lg:min-h-8 lg:min-w-8"
          >
            {isLg ? <PanelLeftClose size={16} aria-hidden="true" /> : <X size={18} aria-hidden="true" />}
          </button>
        </div>

        <nav className="flex shrink-0 flex-col gap-0.5 px-2.5 py-2.5" aria-label={t("Main", "Utama")}>
          {WORKSPACE_LINKS.map((l) => {
            const Icon = l.icon;
            const isCur = active(l.href);
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={isCur ? "page" : undefined}
                className={`flex min-h-[44px] items-center gap-2.5 rounded-ctl border px-2.5 text-[13px] no-underline transition-colors lg:min-h-8 ${
                  isCur
                    ? "border-line bg-panel font-semibold text-ink shadow-(--shadow-card)"
                    : "border-transparent font-medium text-ink-2 hover:bg-panel/70 hover:text-ink"
                }`}
              >
                <Icon size={15} className={isCur ? "text-signal" : "text-ink-3"} aria-hidden="true" />
                <span>{lang === "en" ? l.en : l.id}</span>
              </Link>
            );
          })}
          <div className="my-1 border-t border-line" />
          <Link
            href={STORY_LINK.href}
            className="flex min-h-[44px] items-center gap-2.5 rounded-ctl border border-transparent px-2.5 text-[12.5px] font-medium text-ink-3 no-underline transition-colors hover:bg-panel/70 hover:text-ink lg:min-h-8"
          >
            <Sparkles size={14} aria-hidden="true" />
            <span>{lang === "en" ? STORY_LINK.en : STORY_LINK.id}</span>
          </Link>
        </nav>

        <div ref={setSlotEl} className="min-h-0 flex-1 overflow-y-auto border-t border-line px-3.5 py-3 empty:hidden" />

        <div className="flex shrink-0 flex-col gap-2 border-t border-line bg-panel p-3">
          <div className="flex items-center gap-2">
            <div className="gf-lang shrink-0" role="group" aria-label={t("Language", "Bahasa")}>
              {(["id", "en"] as const).map((l) => (
                <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)}>
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
            <RoleSelect />
          </div>
          <button
            type="button"
            data-testid="tour-menu"
            onClick={() => {
              setMobileOpen(false);
              dispatchEvent(new Event(TOUR_EVENT));
            }}
            className="flex min-h-[44px] w-full cursor-pointer items-center justify-between gap-2 rounded-ctl border border-line-2 bg-panel-2 px-2.5 text-[12.5px] font-semibold text-ink transition-colors hover:bg-rail lg:min-h-8"
          >
            <span className="inline-flex items-center gap-2">
              <Compass size={14} className="text-signal" aria-hidden="true" />
              {t("Feature tour", "Tur fitur")}
            </span>
            <kbd className="hidden rounded border border-line bg-panel px-1.5 py-0.5 text-[10px] font-medium text-ink-3 lg:inline">Alt+T</kbd>
          </button>
        </div>
      </aside>

      {/* Main Workspace Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-2 border-b border-line bg-ground/95 px-[var(--gut)] backdrop-blur-sm">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              data-testid="sidebar-toggle"
              aria-label={t("Open navigation and controls", "Buka navigasi dan kontrol")}
              title={t("Toggle panel ([)", "Buka/tutup panel ([)")}
              onClick={() => (isLg ? setCollapsed(false) : setMobileOpen(true))}
              className={`min-h-[44px] cursor-pointer items-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-2.5 text-[12.5px] font-semibold text-ink transition-colors hover:bg-panel-2 md:min-h-8 ${
                collapsed ? "inline-flex" : "inline-flex lg:hidden"
              }`}
            >
              {isLg ? <PanelLeftOpen size={15} aria-hidden="true" /> : <SlidersHorizontal size={15} aria-hidden="true" />}
              <span>{isLg ? t("Panel", "Panel") : t("Controls", "Kontrol")}</span>
              {isLg && <kbd className="hidden rounded border border-line bg-rail px-1 text-[10px] font-medium text-ink-3 xl:inline">[</kbd>}
            </button>

            <span className="truncate text-[13px] font-semibold text-ink">
              {lang === "en" ? currentPage.en : currentPage.id}
            </span>

            {summary && (
              <button
                type="button"
                onClick={() => (isLg ? setCollapsed(false) : setMobileOpen(true))}
                className={`hidden min-h-[44px] max-w-[320px] cursor-pointer items-center truncate rounded-ctl border border-line bg-panel-2 px-2.5 text-[12px] text-ink-2 hover:border-line-2 md:min-h-7 ${
                  collapsed ? "sm:inline-flex" : "sm:inline-flex lg:hidden"
                }`}
              >
                <span className="truncate">{summary}</span>
              </button>
            )}

            {lv && last && !active("/readiness") && (
              <Link className="hidden no-underline xl:inline-flex" href={`/readiness?${last.q}`} data-testid="last-verdict">
                <StatusChip status={last.verdict} label={`${lang === "en" ? lv.en : lv.id} · ${last.model.toUpperCase()}`} />
              </Link>
            )}
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {!online && (
              <span role="status" data-testid="offline-chip" className="inline-flex min-h-8 items-center gap-1 rounded-full border border-line bg-panel px-3 text-[12.5px] font-semibold text-ink">
                <WifiOff size={14} aria-hidden="true" />
                {t("Offline", "Offline")}
              </span>
            )}
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              aria-label={t("Search (Ctrl+K)", "Cari (Ctrl+K)")}
              className="inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-2.5 text-[12.5px] font-medium text-ink-2 transition-colors hover:text-ink md:min-h-8"
            >
              <SearchIcon size={14} aria-hidden="true" />
              <span className="hidden sm:inline">{t("Search", "Cari")}</span>
              <kbd className="hidden rounded border border-line bg-rail px-1 text-[10px] text-ink-3 lg:inline">Ctrl K</kbd>
            </button>
            <button
              type="button"
              data-testid="tour-topbar"
              onClick={() => dispatchEvent(new Event(TOUR_EVENT))}
              className="hidden min-h-[44px] cursor-pointer items-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-2.5 text-[12.5px] font-semibold text-ink transition-colors hover:bg-panel-2 sm:inline-flex md:min-h-8"
            >
              <Compass size={14} className="text-signal" aria-hidden="true" />
              <span>{t("Tour", "Tur")}</span>
            </button>
            <span data-tour="ask">
              <Pill onClick={() => setOpen(true)}>{t("Ask", "Tanya")}</Pill>
            </span>
          </div>
        </header>

        <AskPanel />
        <Search open={searchOpen} onClose={() => setSearchOpen(false)} pages={ALL_PAGES} />
        <WakeBanner />
        <main className="ws-main">
          <Fragment key={lang}>{children}</Fragment>
        </main>
        <Footer />

        <nav className="gf-bottom" aria-label={t("Quick", "Cepat")}>
          {TABS.map((l) => (
            <Link key={l.href} href={l.href} className={active(l.href) ? "gf-cur" : ""}>
              {lang === "en" ? l.en : l.id}
            </Link>
          ))}
          <button type="button" onClick={() => setMobileOpen(!mobileOpen)} aria-expanded={mobileOpen}>
            {t("More", "Lainnya")}
          </button>
        </nav>
      </div>
    </div>
  );
}
