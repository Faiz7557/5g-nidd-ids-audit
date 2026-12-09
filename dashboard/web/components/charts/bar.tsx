"use client";
import { useMemo } from "react";
import { useLang } from "@/lib/i18n";
import type { Lang } from "@/lib/format";
import { TONE_COLOR, PALETTE, axisStyle, baseOption, fmtUnit, type ChartOption, type ChartUnit, type ToneKey } from "@/lib/echarts";
import { EChart } from "./echart";

export interface BarProps {
  categories: string[];
  values: number[];
  /** Status tone per bar (04 §7: status charts use status tokens). Default = first palette colour. */
  tones?: ToneKey[];
  unit: ChartUnit;
  /** Axis maximum; default 100 for pct, auto otherwise. Axis always starts at 0. */
  max?: number;
  lang: Lang;
}

/** Horizontal bars with direct labels (04 §7). */
export function buildBarOption(p: BarProps): ChartOption {
  return {
    ...baseOption(),
    grid: { left: 8, right: 56, top: 8, bottom: 8, containLabel: true },
    tooltip: { trigger: "item", valueFormatter: (v) => fmtUnit(v as number, p.unit, p.lang) },
    xAxis: { type: "value", min: 0, max: p.max ?? (p.unit === "pct" ? 100 : undefined), ...axisStyle },
    yAxis: { type: "category", data: p.categories, inverse: true, ...axisStyle, splitLine: { show: false } },
    series: [
      {
        type: "bar",
        data: p.values.map((v, i) => ({
          value: v,
          itemStyle: { color: p.tones ? TONE_COLOR[p.tones[i]] : PALETTE[0] },
        })),
        barMaxWidth: 28,
        label: { show: true, position: "right", formatter: (x) => fmtUnit(x.value as number, p.unit, p.lang) },
      },
    ],
  };
}

export function BarChart({ ariaLabel, height, ...p }: Omit<BarProps, "lang"> & { ariaLabel: string; height?: number }) {
  const { lang } = useLang();
  const option = useMemo(() => buildBarOption({ ...p, lang }), [p.categories, p.values, p.tones, p.unit, p.max, lang]); // eslint-disable-line react-hooks/exhaustive-deps
  const table = {
    head: ["", p.unit],
    rows: p.categories.map((c, i) => [c, fmtUnit(p.values[i], p.unit, lang)]),
  };
  return <EChart option={option} ariaLabel={ariaLabel} table={table} height={height} />;
}
