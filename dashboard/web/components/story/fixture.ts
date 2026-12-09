// EXAMPLE DATA ("contoh"): same shape as GET /illusion and the counts of GET /readiness/all, with made-up round
// numbers so nobody mistakes them for results. Used by the dev page and tests when the API is not running.
import type { IllusionData, Val, VerdictCounts } from "./story-data";

const bi = (en: string) => ({ id: `${en} (contoh)`, en: `${en} (example)` });
const v = (label: string, value: number, run_key: string | null = "EX|run|0", unit?: string): Val => ({ label: bi(label), value, run_key, ...(unit ? { unit } : {}) });
const pts = (xs: [string, number][], key = "EX|run|0") => xs.map(([x, y]) => ({ x, y, run_key: key }));

export const EXAMPLE_COUNTS: VerdictCounts = { ready: 0, validate: 6, not_ready: 10 };

export const EXAMPLE_ILLUSION: IllusionData = {
  steps: [
    { n: 0, id: "reported", title: bi("Reported"), before: null, after: v("Reference accuracy", 0.95, null), extra: [], unit: "acc", source: "reference", chart: null, finding: null, note: bi("Example note") },
    {
      n: 1, id: "leak", title: bi("Position leak"), before: null, after: v("Accuracy from two columns", 0.9), extra: [], unit: "acc", source: "run", finding: "F1",
      chart: { kind: "bar", series: [{ name: "acc", points: pts([["Seq", 0.8], ["Offset", 0.85], ["Seq+Offset", 0.9]]) }] }, note: bi("Example note"),
    },
    {
      n: 2, id: "labels", title: bi("Wrong labels"), before: v("Ceiling", 0.8, null), after: v("Model accuracy", 0.75), extra: [], unit: "acc", source: "run", finding: "F2",
      chart: { kind: "bar", series: [{ name: "acc", points: pts([["XGBoost", 0.75]]), ceiling: 0.8 }] }, note: bi("Example note"),
    },
    {
      n: 3, id: "clean", title: bi("Clean labels"), before: null, after: v("Lab score", 0.99), unit: "f1", source: "run", finding: null,
      extra: [{ ...v("Without ICMP", 0.98), unit: "f1" }],
      chart: {
        kind: "dot",
        series: [
          { name: "macro_f1", points: pts([["P1", 0.99], ["P2pola", 0.985], ["P2flow", 0.98]]) },
          { name: "macro_f1_noicmp", points: pts([["P1", 0.985], ["P2pola", 0.98], ["P2flow", 0.975]]) },
        ],
      },
      note: bi("Example note"),
    },
    {
      n: 4, id: "site", title: bi("Other base station"), before: v("Lab score", 0.99), after: v("Other BS score", 0.9),
      extra: [{ ...v("Per-flow score", 0.8), unit: "f1" }, { ...v("SYN Flood per-flow recall", 0.05), unit: "pct" }], unit: "f1", source: "run", finding: "F4",
      chart: {
        kind: "slope",
        series: ["dt", "rf", "xgb"].map((m, i) => ({
          name: m,
          points: [
            ...(m === "rf" ? [] : [0, 1, 2].map((s) => ({ x: "lab", y: 0.97 + i * 0.005 + s * 0.002, run_key: "EX|run|0" }))),
            ...[0, 1, 2].map((s) => ({ x: "other_bs", y: 0.9 - i * 0.02 + s * 0.01, run_key: "EX|run|0" })),
          ],
        })),
      },
      note: bi("Example note"),
    },
    {
      n: 5, id: "ttl", title: bi("TTL shortcut"), before: v("Detection with TTL", 0.4), after: v("Detection without TTL", 0.95), unit: "pct", source: "run", finding: "F8",
      extra: [{ ...v("False alarms/h with TTL", 1), unit: "per_hour" }, { ...v("False alarms/h without TTL", 10), unit: "per_hour" }],
      chart: { kind: "pair", series: [{ name: "synflood_det", points: pts([["with_ttl", 0.4], ["without_ttl", 0.95]]) }] },
      note: bi("Example note"),
    },
  ],
};
