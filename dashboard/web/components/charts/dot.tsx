"use client";
import { useMemo } from "react";
import { useLang } from "@/lib/i18n";
import type { Lang } from "@/lib/format";
import { CONTEXT, PALETTE, axisStyle, baseOption, fmtUnit, type ChartOption, type ChartUnit } from "@/lib/echarts";
import { EChart } from "./echart";

export interface DotProps {
  categories: string[];
  /** One entry per seed: a value per category (null = missing). */
  seeds: { name: string; values: (number | null)[] }[];
  /** Mean per category, drawn as a larger marker next to the seed dots. */
  mean?: (number | null)[];
  unit: ChartUnit;
  lang: Lang;
}

/** Dot plot: one dot per seed beside the mean, so crossing seeds stay visible (04 §7). */
export function buildDotOption(p: DotProps): ChartOption {
  const pts = (vals: (number | null)[]) => vals.map((v, i) => (v === null ? null : [v, p.categories[i]]));
  return {
    ...baseOption(),
    grid: { left: 8, right: 24, top: 8, bottom: 8, containLabel: true },
    tooltip: { trigger: "item", valueFormatter: (v) => fmtUnit(v as number, p.unit, p.lang) },
    xAxis: { type: "value", min: 0, max: p.unit === "pct" ? 100 : undefined, ...axisStyle },
    yAxis: { type: "category", data: p.categories, inverse: true, ...axisStyle, splitLine: { show: true, lineStyle: { color: "#f1f1f1" } } },
    series: [
      ...p.seeds.map((s) => ({
        type: "scatter" as const,
        name: s.name,
        symbolSize: 9,
        itemStyle: { color: CONTEXT, opacity: 0.9 },
        data: pts(s.values) as never,
      })),
      ...(p.mean
        ? [
            {
              type: "scatter" as const,
              name: "mean",
              symbol: "diamond",
              symbolSize: 14,
              itemStyle: { color: PALETTE[0] },
              data: pts(p.mean) as never,
            },
          ]
        : []),
    ],
  };
}

export function DotChart({ ariaLabel, height, ...p }: Omit<DotProps, "lang"> & { ariaLabel: string; height?: number }) {
  const { lang } = useLang();
  const option = useMemo(() => buildDotOption({ ...p, lang }), [p.categories, p.seeds, p.mean, p.unit, lang]); // eslint-disable-line react-hooks/exhaustive-deps
  const table = {
    head: ["", ...p.seeds.map((s) => s.name), ...(p.mean ? ["mean"] : [])],
    rows: p.categories.map((c, i) => [
      c,
      ...p.seeds.map((s) => fmtUnit(s.values[i], p.unit, lang)),
      ...(p.mean ? [fmtUnit(p.mean[i], p.unit, lang)] : []),
    ]),
  };
  return <EChart option={option} ariaLabel={ariaLabel} table={table} height={height} />;
}
