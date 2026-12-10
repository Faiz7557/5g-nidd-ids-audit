import { AskContext } from "@/components/ask-panel";
import { LandingStory, type IllusionPayload } from "@/components/story/landing-story";
import type { IllusionData, VerdictCounts } from "@/components/story/story-data";
import { api, ApiError } from "@/lib/api";

/** Landing page (/): 6-scene animated story of the 99% illusion, leading into the guided tour or dashboard. */
export default async function Home({ searchParams }: PageProps<"/">) {
  const sp = await searchParams;
  let initial: IllusionPayload | null = null;
  try {
    const [illusion, r] = await Promise.all([api<IllusionData>("/illusion"), api<{ counts: VerdictCounts }>("/readiness/all")]);
    initial = { illusion, counts: r.counts };
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
  }
  return (
    <>
      <AskContext value={{ page: "illusion" }} />
      <LandingStory initial={initial} mode={sp.mode === "cards" ? "cards" : undefined} />
    </>
  );
}
