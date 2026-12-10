import { AskContext } from "@/components/ask-panel";
import { notFound } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { RunView, type RunData } from "./run-view";

/** Server component: one run (E-D). `?row=SYNFlood` highlights a class in the confusion matrix. */
export default async function RunPage({ params, searchParams }: PageProps<"/evidence/[key]">) {
  const [{ key }, sp] = await Promise.all([params, searchParams]);
  const k = decodeURIComponent(key); // "|" arrives as %7C
  let data: RunData | null = null;
  try {
    data = await api<RunData>(`/evidence/runs/${encodeURIComponent(k)}`);
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
    if (e.status === 404) notFound();
  }
  return (
    <>
      <AskContext value={{ page: "evidence", run_key: k }} />
      <RunView data={data} runKey={k} row={typeof sp.row === "string" ? sp.row : undefined} />
    </>
  );
}
