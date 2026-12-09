"use client";
import type { ReactNode } from "react";
import { t } from "@/lib/i18n";

/** 04 §5: closed by default; model terms (macro-F1, FPR, ...) belong only here and on Evidence. */
export function ShowMath({ children }: { children: ReactNode }) {
  return (
    <details className="rounded-ctl border border-line bg-panel-2 p-3 text-sm text-ink-2">
      <summary className="min-h-6 cursor-pointer font-semibold text-ink">{t("Show the calculation", "Lihat perhitungan")}</summary>
      <div className="mt-2">{children}</div>
    </details>
  );
}
