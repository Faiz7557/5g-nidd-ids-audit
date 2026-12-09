import { cookies } from "next/headers";
import type { Lang } from "./format";

/** Server-side language from the `lang` cookie; default "id". */
export async function getLang(): Promise<Lang> {
  const v = (await cookies()).get("lang")?.value;
  return v === "en" ? "en" : "id";
}
