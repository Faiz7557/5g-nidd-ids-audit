"use client";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

/** Sequential ramp (04 §3.2). Cells from index 4 up get white text. */
const RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];

/** 04 §5: rows = actual class, normalised per row; raw count in the tooltip; cells ≥ 5% are labelled. */
export function ConfusionGrid({ labels, cm, highlightRow }: { labels: string[]; cm: number[][]; highlightRow?: number }) {
  const { lang } = useLang();
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-0.5 text-xs" data-testid="confusion-grid">
        <caption className="sr-only">{t("Confusion matrix, each row sums to 100%", "Matriks kebingungan, tiap baris berjumlah 100%")}</caption>
        <thead>
          <tr>
            <th scope="col" className="p-1 text-left font-medium text-ink-3">
              {t("Actual \\ Predicted", "Sebenarnya \\ Tebakan")}
            </th>
            {labels.map((l) => (
              <th key={l} scope="col" className="p-1 text-center font-medium text-ink-3">
                {l}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {cm.map((row, r) => {
            const total = row.reduce((a, b) => a + b, 0);
            return (
              <tr key={labels[r]}>
                <th scope="row" className={`whitespace-nowrap p-1 text-left ${r === highlightRow ? "font-bold text-ink" : "font-medium text-ink-3"}`}>
                  {labels[r]}
                </th>
                {row.map((n, c) => {
                  const f = total ? n / total : 0;
                  const bg = RAMP[Math.min(RAMP.length - 1, Math.floor(f * RAMP.length))];
                  return (
                    <td
                      key={c}
                      title={`${labels[r]} → ${labels[c]}: ${fmt(n, { digits: 0, lang })}`}
                      className={`num h-9 min-w-9 rounded-sm text-center ${f * RAMP.length >= 4 ? "text-white" : "text-ink"} ${
                        r === highlightRow ? "outline outline-2 outline-ink" : ""
                      }`}
                      style={{ background: f > 0 ? bg : "var(--panel-2)" }}
                    >
                      {f >= 0.05 ? fmt(f, { pct: true, digits: 0, lang }) : ""}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
