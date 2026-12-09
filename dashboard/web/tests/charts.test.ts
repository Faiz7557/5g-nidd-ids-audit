import { expect, test } from "vitest";
import { buildBarOption } from "@/components/charts/bar";
import { buildDotOption } from "@/components/charts/dot";
import { buildSlopeOption } from "@/components/charts/slope";
import { buildTimelineOption } from "@/components/charts/timeline";
import { TONE_COLOR } from "@/lib/echarts";

// Example numbers only: these tests check option structure, not research results.
type Opt = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const common = (o: Opt) => {
  expect(o.backgroundColor).toBe("transparent");
  expect(o.aria.enabled).toBe(true);
  expect(o.animationDuration).toBeLessThanOrEqual(300);
};

test("bar: starts at 0, status colours, language-aware labels", () => {
  const p = { categories: ["A", "B"], values: [90.5, 20], tones: ["pass", "fail"] as const, unit: "pct" as const };
  const id = buildBarOption({ ...p, tones: [...p.tones], lang: "id" }) as Opt;
  const en = buildBarOption({ ...p, tones: [...p.tones], lang: "en" }) as Opt;
  common(id);
  expect(id.xAxis.min).toBe(0);
  expect(id.series[0].data[0].itemStyle.color).toBe(TONE_COLOR.pass);
  expect(id.series[0].data[1].itemStyle.color).toBe(TONE_COLOR.fail);
  expect(id.series[0].label.formatter({ value: 90.5 })).toBe("90,50%");
  expect(en.series[0].label.formatter({ value: 90.5 })).toBe("90.50%");
});

test("dot: one scatter series per seed plus a mean series", () => {
  const o = buildDotOption({ categories: ["M1", "M2"], seeds: [{ name: "s0", values: [1, null] }, { name: "s1", values: [2, 3] }], mean: [1.5, 3], unit: "score", lang: "id" }) as Opt;
  common(o);
  expect(o.series).toHaveLength(3);
  expect(o.series[0].data).toEqual([[1, "M1"], null]);
  expect(o.series[2].symbol).toBe("diamond");
});

test("slope: two x labels, axis from 0, one line per series", () => {
  const o = buildSlopeOption({ labels: ["X", "Y"], series: [{ name: "M1", values: [95, 40] }], unit: "pct", lang: "en" }) as Opt;
  common(o);
  expect(o.xAxis.data).toEqual(["X", "Y"]);
  expect(o.yAxis.min).toBe(0);
  expect(o.series[0].label.formatter({ dataIndex: 1, value: 40 })).toBe("M1 40.00%");
});

test("timeline: stacked, legend only above 3 series", () => {
  const s = (n: string) => ({ name: n, values: [1, 2], tone: "pass" as const });
  const two = buildTimelineOption({ labels: ["1", "2"], series: [s("a"), s("b")], lang: "id" }) as Opt;
  const four = buildTimelineOption({ labels: ["1", "2"], series: [s("a"), s("b"), s("c"), s("d")], lang: "id" }) as Opt;
  common(two);
  expect(two.series.every((x: Opt) => x.stack === "t")).toBe(true);
  expect(two.legend.show).toBe(false);
  expect(four.legend.top).toBe(0);
});
