import { AskContext } from "@/components/ask-panel";
import { api, ApiError } from "@/lib/api";
import type { Finding } from "@/components/finding-card";
import { TrustView, type TrustData } from "./trust-view";

/** Server component: fetches the 5 static endpoints once; all anchors exist in the first HTML so /trust#F8 scrolls. */
export default async function TrustPage() {
  let data: TrustData | null = null;
  try {
    const [findings, pitfalls, protocol, datasheet, meta] = await Promise.all([
      api<Finding[]>("/audit/findings"),
      api<TrustData["pitfalls"]>("/audit/pitfalls"),
      api<TrustData["protocol"]>("/audit/protocol"),
      api<TrustData["datasheet"]>("/audit/datasheet"),
      api<TrustData["meta"]>("/meta"),
    ]);
    data = { findings, pitfalls, protocol, datasheet, meta };
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
  }
  return (
    <>
      <AskContext value={{ page: "trust" }} />
      <TrustView data={data} />
    </>
  );
}
