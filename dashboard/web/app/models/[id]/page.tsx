import { AskContext } from "@/components/ask-panel";
import { notFound } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { ModelView, type ModelData } from "./model-view";

export default async function ModelPage({ params }: PageProps<"/models/[id]">) {
  const { id } = await params;
  let data: ModelData | null = null;
  try {
    data = await api<ModelData>(`/models/${encodeURIComponent(id)}`);
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
    if (e.status === 404) notFound();
  }
  return (
    <>
      <AskContext value={{ page: "model", model_id: id }} />
      <ModelView data={data} id={id} />
    </>
  );
}
