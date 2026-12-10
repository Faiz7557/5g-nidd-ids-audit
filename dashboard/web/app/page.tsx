import { AskContext } from "@/components/ask-panel";
import { api, ApiError } from "@/lib/api";
import { cfg } from "@/lib/cfg";
import type { Readiness } from "./readiness-view";
import { ReadinessView } from "./readiness-view";

/** Server component: one fetch of /readiness/all; the client view then switches configs without refetching. */
export default async function Home({ searchParams }: PageProps<"/">) {
  const sp = await searchParams;
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(sp)) if (typeof v === "string") qs.set(k, v); // garbage falls back inside cfg.parse
  const { budget } = cfg.parse(qs);
  let initial: Readiness | null = null;
  try {
    initial = await api<Readiness>(`/readiness/all?budget=${budget}`);
  } catch (e) {
    if (!(e instanceof ApiError)) throw e; // sleeping API: the client view keeps retrying (03 §4)
  }
  const { model, feat, data, train_bs, target } = cfg.parse(qs);
  return (
    <>
      <AskContext value={{ page: "readiness", cfg: { model, feat, data, train_bs, target } }} />
      <ReadinessView initial={initial} />
    </>
  );
}
