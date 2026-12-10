import { Player } from "./player";

/** Server component: `?model=<id>` (link from a model card) picks the starting model; Player validates it. */
export default async function ReplayPage({ searchParams }: PageProps<"/replay">) {
  const { model } = await searchParams;
  return <Player initial={typeof model === "string" ? model : undefined} />;
}
