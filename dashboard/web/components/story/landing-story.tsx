"use client";
import { useEffect, useRef, useState } from "react";
import { IllusionStory } from "@/components/story/illusion-story";
import { Pill } from "@/components/pill";
import type { IllusionData, VerdictCounts } from "@/components/story/story-data";
import { WordReveal } from "@/components/word-reveal";
import { api } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";

export interface IllusionPayload {
  illusion: IllusionData;
  counts: VerdictCounts;
}

/** The black scenes need the full window width, so the story root reads --bleed-w/--bleed-ml (story-css.ts). */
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

export function LandingStory({ initial, mode }: { initial: IllusionPayload | null; mode?: "cards" }) {
  const { lang } = useLang();
  const ref = useBleed();
  const [data, setData] = useState(initial);

  useEffect(() => {
    if (data) return;
    let off = false;
    const poll = async () => {
      try {
        const [illusion, r] = await Promise.all([api<IllusionData>("/illusion"), api<{ counts: VerdictCounts }>("/readiness/all")]);
        if (!off) setData({ illusion, counts: r.counts });
      } catch {
        if (!off) timer = setTimeout(poll, 3000);
      }
    };
    let timer = setTimeout(poll, 0);
    return () => {
      off = true;
      clearTimeout(timer);
    };
  }, [data]);

  return (
    <div ref={ref} className="flex flex-col">
      {data ? (
        <IllusionStory illusion={data.illusion} verdictCounts={data.counts} lang={lang} mode={mode} />
      ) : (
        <div className="mx-auto flex min-h-[calc(100svh-64px)] w-full max-w-[1200px] flex-col justify-center gap-5 px-[var(--gut)] py-12">
          <WordReveal as="h1" text={t("The 99% illusion", "Ilusi 99%")} />
          <p className="m-0 max-w-xl text-base text-ink-2" role="status">
            {t(
              "Waking the API to load live 5G-NIDD experiment numbers, one moment.",
              "Sedang membangunkan API untuk memuat angka eksperimen 5G-NIDD, mohon tunggu sebentar.",
            )}
          </p>
          <div className="flex flex-wrap gap-3">
            <Pill href="/readiness?tour=start">{t("Start feature tour", "Mulai tur fitur")}</Pill>
            <Pill href="/readiness" variant="ghost">
              {t("Open dashboard", "Langsung ke dashboard")}
            </Pill>
          </div>
        </div>
      )}
    </div>
  );
}
