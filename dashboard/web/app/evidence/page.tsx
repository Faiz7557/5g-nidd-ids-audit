import { AskContext } from "@/components/ask-panel";
import { api, ApiError } from "@/lib/api";
import { EvidenceView, type EvidenceData } from "./evidence-view";

/** Server component: filters come from the query string; /readiness/all feeds the verdict table (#verdicts). */
export default async function EvidencePage({ searchParams }: PageProps<"/evidence">) {
  const sp = await searchParams;
  const qs = new URLSearchParams();
  for (const k of ["exp", "data", "feat", "scen", "model", "target", "source"]) if (typeof sp[k] === "string" && sp[k]) qs.set(k, sp[k] as string);
  let data: EvidenceData | null = null;
  try {
    const [configs, readiness, meta] = await Promise.all([
      api<EvidenceData["configs"]>(`/evidence/configs?${qs}`),
      api<EvidenceData["readiness"]>("/readiness/all"),
      api<EvidenceData["meta"]>("/meta"),
    ]);
    data = { configs, readiness, meta };
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
  }
  return (
    <>
      <AskContext value={{ page: "evidence" }} />
      <EvidenceView data={data} active={Object.fromEntries(qs)} />
    </>
  );
}
