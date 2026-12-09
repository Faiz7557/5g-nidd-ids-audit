"use client";
import { useEffect, useRef, useState } from "react";
import { IllusionStory } from "@/components/story/illusion-story";
import { stepOf } from "@/components/story/story-data";
import { WordReveal } from "@/components/word-reveal";
import { api } from "@/lib/api";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";
import type { IllusionPayload } from "./page";

/** The black scenes need the full window width, but the page sits in a 1200 px container. The story root reads
 *  --bleed-w/--bleed-ml (story-css.ts): width = viewport minus scrollbar, so no horizontal scroll. */
function useBleed() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const apply = () => {
      el.style.setProperty("--bleed-w", `${document.documentElement.clientWidth}px`);
      el.style.setProperty("--bleed-ml", `${-el.getBoundingClientRect().left}px`);
    };
    apply();
    const ro = new ResizeObserver(apply);
    ro.observe(document.documentElement);
    return () => ro.disconnect();
  }, []);
  return ref;
}

export function Ladder({ initial, mode }: { initial: IllusionPayload | null; mode?: "cards" }) {
  const { lang } = useLang();
  const ref = useBleed();
  const [data, setData] = useState(initial);

  useEffect(() => {
    if (data) return;
    let off = false;
    const poll = async () => {
      try {
        const [illusion, r] = await Promise.all([api<IllusionPayload["illusion"]>("/illusion"), api<{ counts: IllusionPayload["counts"] }>("/readiness/all")]);
        if (!off) setData({ illusion, counts: r.counts });
      } catch {
        if (!off) timer = setTimeout(poll, 3000); // API asleep: the wake banner explains (03 §4)
      }
    };
    let timer = setTimeout(poll, 0);
    return () => {
      off = true;
      clearTimeout(timer);
    };
  }, [data]);

  const pct0 = data ? fmt(stepOf(data.illusion, "reported").after.value, { pct: true, digits: 0, lang }) : "";
  return (
    <div ref={ref} className="flex flex-col gap-6">
      <WordReveal as="h1" text={data ? t(`The ${pct0} illusion`, `Ilusi ${pct0}`) : t("The score illusion", "Ilusi skor")} />
      {data ? (
        <IllusionStory illusion={data.illusion} verdictCounts={data.counts} lang={lang} mode={mode} />
      ) : (
        <p className="m-0 text-sm text-ink-2" role="status">
          {t("Waking the API, one moment.", "Membangunkan API, mohon tunggu.")}
        </p>
      )}
    </div>
  );
}
