"use client";
import { useEffect, useRef } from "react";
import { echarts, type ChartOption } from "@/lib/echarts";

export interface ChartTable {
  head: string[];
  rows: (string | number)[][];
}

/** ECharts wrapper (skill `echarts`): init on mount, ResizeObserver, dispose on unmount. Memoize `option`. */
export function EChart({
  option,
  ariaLabel,
  table,
  height = 260,
}: {
  option: ChartOption;
  ariaLabel: string;
  table: ChartTable;
  height?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    const el = ref.current!;
    const c = echarts.init(el, null, { renderer: "canvas" });
    chart.current = c;
    const ro = new ResizeObserver(() => c.resize());
    ro.observe(el);
    return () => {
      ro.disconnect();
      c.dispose();
      chart.current = null;
    };
  }, []);

  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    chart.current?.setOption({ ...option, ...(reduce ? { animation: false } : {}) }, { notMerge: true });
  }, [option]);

  return (
    <figure className="m-0">
      <div ref={ref} role="img" aria-label={ariaLabel} data-testid="echart" style={{ width: "100%", height }} />
      <table className="sr-only">
        <caption>{ariaLabel}</caption>
        <thead>
          <tr>
            {table.head.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((r, i) => (
            <tr key={i}>
              {r.map((c, j) => (j === 0 ? <th key={j} scope="row">{c}</th> : <td key={j}>{c}</td>))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
