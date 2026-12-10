"use client";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";
import type { Finding } from "./finding-card";

type Item = { href: string; label: string; kind: string; hay: string };
type Page = { href: string; en: string; id: string };

const CLASSES: [string, string][] = [
  ["Benign", "Benign"],
  ["SYNFlood", "SYN Flood"],
  ["HTTPFlood", "HTTP Flood"],
  ["UDPFlood", "UDP Flood"],
  ["ICMPFlood", "ICMP Flood"],
  ["SlowrateDoS", "Slowrate DoS"],
  ["SYNScan", "SYN Scan"],
  ["UDPScan", "UDP Scan"],
  ["TCPConnectScan", "TCP Connect Scan"],
];
const REF_RUN = encodeURIComponent("B|F2|P3b|0|xgb|9c"); // class rows open in the paper's reference run

/** Command search (Ctrl K) over a small client index: pages, 9 classes, 8 findings, run keys. */
export function Search({ open, onClose, pages }: { open: boolean; onClose: () => void; pages: readonly Page[] }) {
  const { lang } = useLang();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [at, setAt] = useState(0);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [runs, setRuns] = useState<string[]>([]);
  const input = useRef<HTMLInputElement>(null);
  const opener = useRef<Element | null>(null);
  const loaded = useRef(false);

  useEffect(() => {
    if (!open) return;
    opener.current = document.activeElement;
    input.current?.focus();
    if (!loaded.current) {
      loaded.current = true;
      api<Finding[]>("/audit/findings").then(setFindings, () => (loaded.current = false));
      api<{ rep0_key: string }[]>("/evidence/configs").then((c) => setRuns(c.map((r) => r.rep0_key)), () => (loaded.current = false));
    }
    return () => (opener.current as HTMLElement | null)?.focus?.();
  }, [open]);

  const [kPage, kClass, kFinding] = [t("Page", "Halaman"), t("Class", "Kelas"), t("Finding", "Temuan")]; // t() reads context: not inside useMemo
  const items = useMemo<Item[]>(
    () => [
      ...pages.map((p) => ({ href: p.href, kind: kPage, label: lang === "en" ? p.en : p.id, hay: `${p.en} ${p.id}` })),
      ...CLASSES.map(([k, n]) => ({ href: `/evidence/${REF_RUN}?row=${k}`, kind: kClass, label: n, hay: `${n} ${k}` })),
      ...findings.map((f) => ({ href: `/trust#${f.id}`, kind: kFinding, label: `${f.id} ${f.title[lang]}`, hay: `${f.id} ${f.title.en} ${f.title.id}` })),
      ...runs.map((k) => ({ href: `/evidence/${encodeURIComponent(k)}`, kind: "Run", label: k, hay: k })),
    ],
    [pages, findings, runs, lang, kPage, kClass, kFinding],
  );
  const hits = useMemo(() => {
    const w = q.toLowerCase().split(/\s+/).filter(Boolean);
    return (w.length ? items.filter((i) => w.every((x) => i.hay.toLowerCase().includes(x))) : items.filter((i) => i.kind === items[0]?.kind)).slice(0, 10);
  }, [q, items]);

  function go(i: Item | undefined) {
    if (!i) return;
    close();
    router.push(i.href);
  }
  function close() {
    setQ("");
    setAt(0);
    onClose();
  }
  function onKey(e: KeyboardEvent) {
    if (e.key === "Escape") close();
    else if (e.key === "ArrowDown") {
      e.preventDefault();
      setAt((a) => Math.min(a + 1, hits.length - 1));
    }
    else if (e.key === "ArrowUp") {
      e.preventDefault();
      setAt((a) => Math.max(a - 1, 0));
    }
    else if (e.key === "Enter") {
      e.preventDefault();
      go(hits[at]);
    }
    else if (e.key === "Tab") e.preventDefault(); // single focus stop: the input
  }

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-start justify-center bg-black/30 p-4 pt-[12vh]" onMouseDown={(e) => e.target === e.currentTarget && close()}>
      <div role="dialog" aria-modal="true" aria-label={t("Search", "Cari")} onKeyDown={onKey} className="w-full max-w-[560px] rounded-card border border-line bg-rail p-3 shadow-(--shadow-float)">
        <input
          ref={input}
          role="combobox"
          aria-expanded="true"
          aria-controls="search-list"
          aria-activedescendant={hits[at] ? `sr-${at}` : undefined}
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setAt(0);
          }}
          placeholder={t("Search pages, classes, findings, runs", "Cari halaman, kelas, temuan, run")}
          aria-label={t("Search", "Cari")}
          className="h-11 w-full rounded-ctl border border-line-2 bg-panel px-3 text-[14px] text-ink"
        />
        <ul id="search-list" role="listbox" className="m-0 mt-2 flex max-h-[50vh] list-none flex-col gap-0.5 overflow-y-auto p-0">
          {hits.map((h, i) => (
            <li
              key={h.href + h.label}
              id={`sr-${i}`}
              role="option"
              aria-selected={i === at}
              onMouseEnter={() => setAt(i)}
              onClick={() => go(h)}
              className={`flex cursor-pointer items-baseline gap-2 rounded-ctl px-3 py-2 text-[13.5px] text-ink ${i === at ? "bg-panel-2" : ""}`}
            >
              <span className="w-16 shrink-0 text-[11.5px] font-semibold uppercase text-ink-3">{h.kind}</span>
              <span className="num min-w-0 truncate">{h.label}</span>
            </li>
          ))}
          {hits.length === 0 && <li className="px-3 py-2 text-[13px] text-ink-3">{t("No match", "Tidak ada yang cocok")}</li>}
        </ul>
      </div>
    </div>
  );
}
