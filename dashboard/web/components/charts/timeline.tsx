"use client";
import { useMemo } from "react";
import { useLang } from "@/lib/i18n";
import type { Lang } from "@/lib/format";
import { TONE_COLOR, axisStyle, baseOption, fmtUnit, type ChartOption, type ToneKey } from "@/lib/echarts";
import { EChart } from "./echart";

export interface TimelineProps {
  /** Time bucket labels, e.g. minutes of the replay. */
  labels: string[];
  /** Stacked counts per bucket, e.g. caught attacks and false alarms. */
  series: { name: string; values: number[]; tone: ToneKey }[];
  lang: Lang;
}

/** Stacked counts over time (replay). Legend only when more than 3 series (04 §7). */
export function buildTimelineOption(p: TimelineProps): ChartOption {
  return {
    ...baseOption(),
    grid: { left: 8, right: 16, top: p.series.length > 3 ? 32 : 8, bottom: 8, containLabel: true },
    legend: p.series.length > 3 ? { top: 0 } : { show: false },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v) => fmtUnit(v as number, "count", p.lang) },
    xAxis: { type: "category", data: p.labels, ...axisStyle, splitLine: { show: false } },
    yAxis: { type: "value", min: 0, ...axisStyle },
    series: p.series.map((s) => ({
      type: "bar" as const,
      name: s.name,
      stack: "t",
      data: s.values,
      itemStyle: { color: TONE_COLOR[s.tone] },
    })),
  };
}

export function TimelineChart({ ariaLabel, height, ...p }: Omit<TimelineProps, "lang"> & { ariaLabel: string; height?: number }) {
  const { lang } = useLang();
  const option = useMemo(() => buildTimelineOption({ ...p, lang }), [p.labels, p.series, lang]); // eslint-disable-line react-hooks/exhaustive-deps
  const table = {
    head: ["", ...p.series.map((s) => s.name)],
    rows: p.labels.map((l, i) => [l, ...p.series.map((s) => fmtUnit(s.values[i], "count", lang))]),
  };
  return <EChart option={option} ariaLabel={ariaLabel} table={table} height={height} />;
}
