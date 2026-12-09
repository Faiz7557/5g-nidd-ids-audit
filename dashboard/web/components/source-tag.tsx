"use client";
import { Info } from "lucide-react";
import { useLang } from "@/lib/i18n";

export type SourceKind = "estimate" | "demo" | "ai" | "template" | "heuristic" | "reference";

const KIND: Record<SourceKind, { id: string; en: string; cls: string }> = {
  estimate: { id: "Estimasi", en: "Estimate", cls: "bg-info-soft text-info-ink" },
  heuristic: { id: "Heuristik", en: "Heuristic", cls: "bg-info-soft text-info-ink" },
  reference: { id: "Rujukan", en: "Reference", cls: "bg-info-soft text-info-ink" },
  ai: { id: "AI", en: "AI", cls: "bg-info-soft text-info-ink" },
  demo: { id: "Demo", en: "Demo", cls: "bg-na-soft text-na-ink" },
  template: { id: "Template", en: "Template", cls: "bg-na-soft text-na-ink" },
};

export function SourceTag({ kind }: { kind: SourceKind }) {
  const { lang } = useLang();
  const k = KIND[kind];
  return (
    <span data-testid="source-tag" className={`inline-flex h-5 items-center gap-1 rounded-ctl px-1.5 text-[11px] font-semibold ${k.cls}`}>
      <Info size={11} aria-hidden="true" />
      {k[lang]}
    </span>
  );
}
