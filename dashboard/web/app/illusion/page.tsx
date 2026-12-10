import { AskContext } from "@/components/ask-panel";
import { api, ApiError } from "@/lib/api";
import type { IllusionData, VerdictCounts } from "@/components/story/story-data";
import { Ladder } from "./ladder";

export interface IllusionPayload {
  illusion: IllusionData;
  counts: VerdictCounts;
}

/** Server component: fetch /illusion and /readiness/all once; the client part handles language, mode and the sleeping API. */
export default async function IllusionPage({ searchParams }: PageProps<"/illusion">) {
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
      <Ladder initial={initial} mode={sp.mode === "cards" ? "cards" : undefined} />
    </>
  );
}
