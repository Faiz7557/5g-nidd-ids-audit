"use client";
/*
 * IllusionStory: the /illusion scroll story (03 §3.2). Scene engine ported from the Glyph Fan Motion template, see scroll-story.tsx.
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
import { useMemo, useState, useSyncExternalStore } from "react";
import type { Lang } from "@/lib/format";
import { t } from "@/lib/i18n";
import { CardsMode } from "./cards-mode";
import { ScrollStory } from "./scroll-story";
import { buildStory, type IllusionData, type VerdictCounts } from "./story-data";

const RM = "(prefers-reduced-motion: reduce)";
const subscribe = (cb: () => void) => {
  const m = window.matchMedia(RM);
  m.addEventListener("change", cb);
  return () => m.removeEventListener("change", cb);
};
const reducedNow = () => window.matchMedia(RM).matches;

export interface IllusionStoryProps {
  /** GET /illusion */
  illusion: IllusionData;
  /** counts from GET /readiness/all */
  verdictCounts: VerdictCounts;
  lang: Lang;
  /** Force a mode (the page passes "cards" for ?mode=cards). Default: cards under reduced motion, else story. */
  mode?: "story" | "cards";
}

export function IllusionStory({ illusion, verdictCounts, lang, mode }: IllusionStoryProps) {
  const reduced = useSyncExternalStore(subscribe, reducedNow, () => false);
  const [manual, setManual] = useState<"story" | "cards" | null>(null);
  const model = useMemo(() => buildStory(illusion, verdictCounts, lang), [illusion, verdictCounts, lang]);
  const eff = manual ?? mode ?? (reduced ? "cards" : "story");
  const cards = eff === "cards";

  const toggle = (
    <button
      type="button"
      data-testid="story-mode-toggle"
      onClick={() => setManual(cards ? "story" : "cards")}
      className={
        "inline-flex h-[44px] cursor-pointer items-center rounded-ctl border border-line-2 bg-ground px-3.5 text-[12.5px] font-semibold text-ink md:h-8 " +
        (cards ? "" : "fixed bottom-4 left-4 z-40 shadow-(--shadow-float)")
      }
    >
      {cards ? t("Story mode", "Mode cerita") : t("Card mode", "Mode kartu")}
    </button>
  );

  return (
    <div className="flex flex-col">
      {cards ? <div className="mx-auto flex w-full max-w-[1200px] justify-end px-[var(--gut)] pt-4">{toggle}</div> : toggle}
      {cards ? <CardsMode illusion={illusion} model={model} lang={lang} /> : <ScrollStory model={model} lang={lang} />}
    </div>
  );
}
