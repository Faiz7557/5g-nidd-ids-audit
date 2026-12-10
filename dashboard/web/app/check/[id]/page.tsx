import { ReportView } from "./report-view";

export default async function CheckResultPage({ params }: PageProps<"/check/[id]">) {
  const { id } = await params;
  return <ReportView id={id} />;
}
