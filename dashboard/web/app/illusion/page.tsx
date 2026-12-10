import { redirect } from "next/navigation";

/** Legacy /illusion route redirects to / (preserving query params like ?mode=cards; browsers preserve #hash). */
export default async function IllusionRedirectPage({ searchParams }: PageProps<"/illusion">) {
  const sp = await searchParams;
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(sp)) {
    if (typeof v === "string") qs.set(k, v);
  }
  redirect(qs.size ? `/?${qs}` : "/");
}
