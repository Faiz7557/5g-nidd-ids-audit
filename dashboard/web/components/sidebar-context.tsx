"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";

interface SidebarState {
  slotEl: HTMLElement | null;
  setSlotEl: (el: HTMLElement | null) => void;
  collapsed: boolean;
  setCollapsed: (v: boolean) => void;
  toggleCollapsed: () => void;
  mobileOpen: boolean;
  setMobileOpen: (v: boolean) => void;
  summary: string | null;
  setSummary: (v: string | null) => void;
  ensureOpen: () => void;
  closeMobile: () => void;
}

const Ctx = createContext<SidebarState | null>(null);

export function SidebarProvider({ children }: { children: ReactNode }) {
  const [slotEl, setSlotEl] = useState<HTMLElement | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [summary, setSummary] = useState<string | null>(null);

  const toggleCollapsed = useCallback(() => setCollapsed((c) => !c), []);
  const ensureOpen = useCallback(() => {
    setCollapsed(false);
    if (typeof window !== "undefined" && window.innerWidth < 1024) {
      setMobileOpen(true);
    }
  }, []);
  const closeMobile = useCallback(() => setMobileOpen(false), []);

  const value = useMemo(
    () => ({
      slotEl,
      setSlotEl,
      collapsed,
      setCollapsed,
      toggleCollapsed,
      mobileOpen,
      setMobileOpen,
      summary,
      setSummary,
      ensureOpen,
      closeMobile,
    }),
    [slotEl, collapsed, toggleCollapsed, mobileOpen, summary, ensureOpen, closeMobile],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSidebar() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useSidebar outside SidebarProvider");
  return v;
}

/** Portals page-specific controls into the unified left sidebar while keeping state inside the page component. */
export function SidebarControls({
  title,
  summary,
  children,
}: {
  title: string;
  summary?: string | null;
  children: ReactNode;
}) {
  const { slotEl, setSummary } = useSidebar();

  useEffect(() => {
    setSummary(summary ?? null);
    return () => setSummary(null);
  }, [summary, setSummary]);

  if (!slotEl) return null;
  return createPortal(
    <div className="flex flex-col gap-3">
      <p className="m-0 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-3">{title}</p>
      {children}
    </div>,
    slotEl,
  );
}
