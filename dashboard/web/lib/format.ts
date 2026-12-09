export type Lang = "id" | "en";

export interface FmtOpts {
  digits?: number;
  pct?: boolean;
  lang?: Lang;
}

/** Number formatter shared by every component (04 §3.3). null renders as an en dash. */
export function fmt(n: number | null, o: FmtOpts = {}): string {
  if (n === null || Number.isNaN(n)) return "–";
  const { pct = false, lang = "id" } = o;
  const v = pct ? n * 100 : n;
  const digits = o.digits ?? (pct ? 2 : Number.isInteger(v) ? 0 : 2);
  const s = new Intl.NumberFormat(lang === "id" ? "id-ID" : "en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    useGrouping: true,
  }).format(v);
  return pct ? `${s}%` : s;
}
