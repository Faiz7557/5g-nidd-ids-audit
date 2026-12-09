/*
 * Pixel icon renderer ported from the Glyph Fan Motion template (the PIX format and PixelIcon).
 * The icon set itself is new: network themed, drawn for NIDD Gate.
 *
 * MIT License
 *
 * Copyright (c) 2026 Kedhareswer Naidu
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
import type { ReactNode } from "react";

type Px = "." | "k" | "b" | "w";

/** 10x10 grids: k = ink, b = blue, w = white, . = empty. */
export const PIX: Record<string, string[]> = {
  packet: ["..........", "kkkkkkkkkk", "kkbbbbbbkk", "kwkbbbbkwk", "kwwkbbkwwk", "kwwwkkwwwk", "kwwwwwwwwk", "kwwwwwwwwk", "kkkkkkkkkk", ".........."],
  server: ["kkkkkkkkkk", "kbbbbbbwbk", "kkkkkkkkkk", "kbbbbbbwbk", "kkkkkkkkkk", "kbbbbbbwbk", "kkkkkkkkkk", "....kk....", "..kkkkkk..", ".........."],
  lock: ["...kkkk...", "..k....k..", "..k....k..", "..k....k..", ".kkkkkkkk.", ".kbbbbbbk.", ".kbbkkbbk.", ".kbbkkbbk.", ".kbbbbbbk.", ".kkkkkkkk."],
  antenna: ["....kk....", "..k.kk.k..", ".k..kk..k.", "..k.kk.k..", "....kk....", "...kbbk...", "...kbbk...", "..kkbbkk..", ".kk.bb.kk.", "kk..kk..kk"],
  signal: ["........kk", "........bk", "....kk..bk", "....bk..bk", "kk..bk..bk", "bk..bk..bk", "bk..bk..bk", "bk..bk..bk", "kkkkkkkkkk", ".........."],
  router: ["..k....k..", "..k....k..", "..k....k..", "kkkkkkkkkk", "kbbbbbbbbk", "kbwbwbbbbk", "kbbbbbbbbk", "kkkkkkkkkk", "..........", ".........."],
  shield: ["kkkkkkkkkk", "kbbbkkbbbk", "kbbbkkbbbk", "kbkkkkkkbk", "kbbbkkbbbk", ".kbbkkbbk.", "..kbkkbk..", "...kkkk...", "....kk....", ".........."],
  globe: ["...kkkk...", ".kkbbbbkk.", "kbbkbbkbbk", "kkkkkkkkkk", "kbbkbbkbbk", "kbbkbbkbbk", "kkkkkkkkkk", "kbbkbbkbbk", ".kkbbbbkk.", "...kkkk..."],
  wifi: ["..........", "..kkkkkk..", ".kbbbbbbk.", "kb.kkkk.bk", "k.kbbbbk.k", "..kb..bk..", "...kkkk...", "....bb....", "....kk....", ".........."],
  chip: ["..k.k.k.k.", "kkkkkkkkkk", ".kbbbbbbk.", "kkbwwwwbkk", ".kbwkkwbk.", "kkbwkkwbkk", ".kbwwwwbk.", "kkbbbbbbkk", "kkkkkkkkkk", "..k.k.k.k."],
  monitor: ["kkkkkkkkkk", "kbbbbbbbbk", "kbwbbbbbbk", "kbbbbbbbbk", "kbbbbbbbbk", "kbbbbbbbbk", "kkkkkkkkkk", "....kk....", "..kkkkkk..", ".........."],
  cloud: ["..........", "...kkk....", "..kwwwk...", ".kwwwwwkk.", ".kwwwwwwwk", "kwwwwwwwwk", "kwwbwwwbwk", ".kkkkkkkk.", "..........", ".........."],
  plug: ["..k....k..", "..k....k..", ".kkkkkkkk.", ".kbbbbbbk.", ".kbbbbbbk.", ".kkkkkkkk.", "...kbbk...", "...kbbk...", "....kk....", "....kk...."],
};
export const ICON_ORDER = ["packet", "server", "lock", "antenna", "signal", "router", "shield", "globe", "wifi", "chip", "monitor", "cloud", "plug"];

export function PixelIcon({ name }: { name: string }) {
  const rows = PIX[name] || PIX.packet;
  const rects: ReactNode[] = [];
  rows.forEach((row, y) => {
    let x = 0;
    while (x < row.length) {
      const c = row[x] as Px;
      let e = x;
      while (e < row.length && row[e] === c) e++;
      if (c !== ".") {
        const fill = c === "k" ? "currentColor" : c === "b" ? "#2f8cff" : "#ffffff";
        rects.push(<rect key={y + "-" + x} x={x} y={y} width={e - x} height={1} fill={fill} />);
      }
      x = e;
    }
  });
  return (
    <svg viewBox="0 0 10 10" shapeRendering="crispEdges" aria-hidden="true">
      {rects}
    </svg>
  );
}
