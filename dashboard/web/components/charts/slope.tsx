"use client";
import { useMemo } from "react";
import { useLang } from "@/lib/i18n";
import type { Lang } from "@/lib/format";
import { PALETTE, axisStyle, baseOption, fmtUnit, type ChartOption, type ChartUnit } from "@/lib/echarts";
import { EChart } from "./echart";

export interface SlopeProps {
  /** Exactly two labels: before and after (e.g. random test, other base station). */
  labels: [string, string];
  series: { name: string; values: [number, number] }[];
  unit: ChartUnit;
  lang: Lang;
}

/** Slope chart: one line per series, direct name labels instead of a legend (04 §7). Axis starts at 0. */
export function buildSlopeOption(p: SlopeProps): ChartOption {
  return {
    ...baseOption(),
    grid: { left: 8, right: 120, top: 16, bottom: 8, containLabel: true },
    tooltip: { trigger: "item", valueFormatter: (v) => fmtUnit(v as number, p.unit, p.lang) },
    xAxis: { type: "category", data: p.labels, boundaryGap: false, ...axisStyle, splitLine: { show: false } },
    yAxis: { type: "value", min: 0, max: p.unit === "pct" ? 100 : undefined, ...axisStyle },
    series: p.series.map((s, i) => ({
      type: "line" as const,
      name: s.name,
      data: s.values,
      symbolSize: 9,
      lineStyle: { width: 2.5, color: PALETTE[i % PALETTE.length] },
      itemStyle: { color: PALETTE[i % PALETTE.length] },
      label: {
        show: true,
        formatter: (x: { dataIndex: number; value?: unknown }) =>
          x.dataIndex === 1 ? `${s.name} ${fmtUnit(x.value as number, p.unit, p.lang)}` : fmtUnit(x.value as number, p.unit, p.lang),
        position: "right" as const,
      },
    })),
  };
}

export function SlopeChart({ ariaLabel, height, ...p }: Omit<SlopeProps, "lang"> & { ariaLabel: string; height?: number }) {
  const { lang } = useLang();
  const option = useMemo(() => buildSlopeOption({ ...p, lang }), [p.labels, p.series, p.unit, lang]); // eslint-disable-line react-hooks/exhaustive-deps
  const table = {
    head: ["", p.labels[0], p.labels[1]],
    rows: p.series.map((s) => [s.name, fmtUnit(s.values[0], p.unit, lang), fmtUnit(s.values[1], p.unit, lang)]),
  };
  return <EChart option={option} ariaLabel={ariaLabel} table={table} height={height} />;
}
