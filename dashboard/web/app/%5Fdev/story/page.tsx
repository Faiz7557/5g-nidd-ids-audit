"use client";
// Dev-only page for IllusionStory (URL: /_dev/story; the folder is %5Fdev for the same reason as /_dev/components).
// Data: the live API when it answers at API_BASE, otherwise the EXAMPLE fixture (marked on screen).
import { useEffect, useState } from "react";
import { notFound } from "next/navigation";
import { IllusionStory } from "@/components/story/illusion-story";
import { EXAMPLE_COUNTS, EXAMPLE_ILLUSION } from "@/components/story/fixture";
import type { IllusionData, VerdictCounts } from "@/components/story/story-data";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";

export default function StoryDev() {
  if (process.env.NODE_ENV === "production") notFound();
  const { lang } = useLang();
  const [data, setData] = useState<{ illusion: IllusionData; counts: VerdictCounts; live: boolean }>({ illusion: EXAMPLE_ILLUSION, counts: EXAMPLE_COUNTS, live: false });

  useEffect(() => {
    let off = false;
    Promise.all([api<IllusionData>("/illusion"), api<{ counts: VerdictCounts }>("/readiness/all")])
      .then(([illusion, r]) => !off && setData({ illusion, counts: r.counts, live: true }))
      .catch(() => {}); // API asleep: keep the example data
    return () => {
      off = true;
    };
  }, []);

  return (
    <div>
      <p className="m-0 mb-3 text-[12.5px] text-ink-3" data-testid="story-source">
        {data.live ? "data: API" : "data: EXAMPLE fixture (contoh), API not reachable"}
      </p>
      <IllusionStory illusion={data.illusion} verdictCounts={data.counts} lang={lang} />
    </div>
  );
}
