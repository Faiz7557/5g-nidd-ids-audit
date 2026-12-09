// Modular ECharts registration (skill `echarts`; 04 §7). Only what the charts use.
import * as echarts from "echarts/core";
import { BarChart, LineChart, ScatterChart } from "echarts/charts";
import {
  AriaComponent,
  DatasetComponent,
  GridComponent,
  LegendComponent,
  MarkAreaComponent,
  MarkLineComponent,
  TooltipComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { ComposeOption } from "echarts/core";
import type { BarSeriesOption, LineSeriesOption, ScatterSeriesOption } from "echarts/charts";
import type {
  DatasetComponentOption,
  GridComponentOption,
  LegendComponentOption,
  MarkAreaComponentOption,
  MarkLineComponentOption,
  TooltipComponentOption,
} from "echarts/components";
import { fmt, type Lang } from "./format";

echarts.use([
  BarChart,
  LineChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DatasetComponent,
  AriaComponent,
  MarkLineComponent,
  MarkAreaComponent,
  CanvasRenderer,
]);

export type ChartOption = ComposeOption<
  | BarSeriesOption
  | LineSeriesOption
  | ScatterSeriesOption
  | GridComponentOption
  | TooltipComponentOption
  | LegendComponentOption
  | DatasetComponentOption
  | MarkLineComponentOption
  | MarkAreaComponentOption
>;
export { echarts };

/** Categorical palette, fixed order (04 §3.2, same as paper/script/style.py). */
export const PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
export const GRID = "#e7e7e7";
export const AXIS = "#c2c2c2";
export const CONTEXT = "#b8b8b8";
const INK_2 = "#5c5c5c"; // oklch(0.371 0 0) ≈ #525252; chart text kept readable on white
/** Status colours (04 §3.1). Canvas cannot read CSS variables, so the hex values are mirrored here. */
export const TONE_COLOR = {
  pass: "#2a9a5a",
  warn: "#e39a12",
  fail: "#d8402a",
  leak: "#7c4ddb",
  na: "#7d8088",
  info: "#3b6fd4",
} as const;
export type ToneKey = keyof typeof TONE_COLOR;

export type ChartUnit = "pct" | "score" | "count";

/** Number text for labels/tooltips. pct = value already in percent units (e.g. 40.09). */
export function fmtUnit(v: number | null, unit: ChartUnit, lang: Lang): string {
  if (v === null) return "–";
  if (unit === "pct") return `${fmt(v, { digits: 2, lang })}%`;
  if (unit === "score") return fmt(v, { digits: 4, lang });
  return fmt(v, { digits: 0, lang });
}

/** Shared option base: transparent, token colours, aria on, animation ≤ 300 ms. */
export function baseOption(): ChartOption {
  return {
    backgroundColor: "transparent",
    color: PALETTE,
    textStyle: { fontFamily: "Inter, system-ui, sans-serif", color: INK_2, fontSize: 12 },
    aria: { enabled: true, decal: { show: false } }, // arsir membuat bar sulit dibaca; status sudah ditandai label + kata
    animationDuration: 300,
    animationDurationUpdate: 300,
  };
}

export const axisStyle = {
  axisLine: { lineStyle: { color: AXIS } },
  axisTick: { show: false },
  axisLabel: { color: INK_2 },
  splitLine: { lineStyle: { color: GRID } },
} as const;
