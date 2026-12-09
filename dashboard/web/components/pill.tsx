"use client";
/*
 * Pill style (.gf-pill) adapted from the Glyph Fan Motion template.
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
import Link from "next/link";
import type { ReactNode } from "react";

/**
 * 04 §5: 32 px (44 px on phones), radius 8, ink background, 12.5 px 600 text, arrow nudges 2 px on hover.
 * Built from utilities, not the global .gf-pill rule, because that rule is unlayered and cannot be overridden for the phone height.
 * "!" suffixes beat the global `a { color: inherit }`.
 */
export function Pill({
  href,
  onClick,
  variant = "ink",
  children,
}: {
  href?: string;
  onClick?: () => void;
  variant?: "ink" | "ghost";
  children: ReactNode;
}) {
  const cls =
    "group inline-flex h-[44px] md:h-8 items-center gap-2 whitespace-nowrap rounded-ctl px-3.5 text-[12.5px] font-semibold cursor-pointer " +
    (variant === "ink" ? "bg-ink text-ground!" : "border border-line-2 bg-transparent text-ink!");
  const inner = (
    <>
      {children}
      <b aria-hidden="true" className="font-semibold transition-transform duration-200 group-hover:translate-x-0.5">
        →
      </b>
    </>
  );
  return href ? (
    <Link href={href} className={cls}>
      {inner}
    </Link>
  ) : (
    <button type="button" onClick={onClick} className={cls}>
      {inner}
    </button>
  );
}
