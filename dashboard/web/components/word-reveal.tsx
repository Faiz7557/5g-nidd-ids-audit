"use client";
/*
 * Staggered word entrance adapted from the Glyph Fan Motion template.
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
import { useEffect, useState } from "react";

/** Page title: words fade in 40 ms apart, total ≤ 500 ms (04 §8). Full text stays in aria-label; spans are aria-hidden. */
export function WordReveal({ as: Tag, text }: { as: "h1" | "h2"; text: string }) {
  const words = text.split(" ");
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const gap = reduce ? 0 : Math.min(40, 500 / words.length);
    const timers = words.map((_, i) => setTimeout(() => setShown(i + 1), gap * i));
    return () => timers.forEach(clearTimeout);
  }, [text]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Tag className="page-h1" aria-label={text}>
      {words.map((w, i) => (
        <span
          key={i}
          aria-hidden="true"
          className="inline-block whitespace-pre transition-[opacity,transform] duration-300 motion-reduce:transition-none"
          style={{ opacity: i < shown ? 1 : 0, transform: i < shown ? "none" : "translateY(6px)" }}
        >
          {w}
          {i < words.length - 1 ? " " : ""}
        </span>
      ))}
    </Tag>
  );
}
