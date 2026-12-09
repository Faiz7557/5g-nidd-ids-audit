export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export const API_BASE =
  (typeof window === "undefined" ? process.env.API_URL : process.env.NEXT_PUBLIC_API_URL) ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

async function cookie(name: string): Promise<string | undefined> {
  if (typeof window === "undefined") {
    const { cookies } = await import("next/headers");
    return (await cookies()).get(name)?.value;
  }
  return document.cookie
    .split("; ")
    .find((c) => c.startsWith(name + "="))
    ?.slice(name.length + 1);
}

/** Typed fetch to the NIDD Gate API. Sends X-Role from the `role` cookie. */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const role = await cookie("role");
  if (role && !headers.has("X-Role")) headers.set("X-Role", role);
  if (init.body && !headers.has("Content-Type") && typeof init.body === "string")
    headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(API_BASE + path, { cache: "no-store", ...init, headers });
  } catch {
    throw new ApiError(0, "network", "API unreachable");
  }
  if (!res.ok) {
    let code = "http_error";
    let message = res.statusText;
    try {
      const e = (await res.json()).error;
      if (e) {
        code = e.code ?? code;
        const lang = (await cookie("lang")) === "en" ? "en" : "id";
        message = typeof e.message === "string" ? e.message : (e.message?.[lang] ?? message);
      }
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, code, message);
  }
  return (await res.json()) as T;
}
