"use client";
import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";
import { t } from "@/lib/i18n";

export type Wake = "ok" | "waking" | "down";

const EVERY_MS = 5000;
const MAX_TRIES = 24;

/** Polls /health. "ok" until the first failure, then "waking" until it answers, "down" after 24 tries. */
export function useWake(): Wake {
  const [state, setState] = useState<Wake>("ok");
  useEffect(() => {
    let stop = false;
    let tries = 0;
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      tries++;
      let up = false;
      try {
        up = (await fetch(API_BASE + "/health", { cache: "no-store" })).ok;
      } catch {
        /* sleeping server */
      }
      if (stop) return;
      if (up) return setState("ok");
      if (tries >= MAX_TRIES) return setState("down");
      setState("waking");
      timer = setTimeout(poll, EVERY_MS);
    };
    poll();
    return () => {
      stop = true;
      clearTimeout(timer);
    };
  }, []);
  return state;
}

export function WakeBanner() {
  const wake = useWake();
  if (wake === "ok") return null;
  return (
    <div role="status" className="wake" data-state={wake} data-testid="wake-banner">
      <strong>
        {wake === "waking"
          ? t("Server is waking up", "Server sedang dibangunkan")
          : t("Server is not responding", "Server tidak merespons")}
      </strong>
      <span>
        {wake === "waking"
          ? t(
              "The free server sleeps when idle. It is usually ready within a minute and this page fills in by itself.",
              "Server gratis tidur saat sepi. Biasanya siap dalam sekitar satu menit dan halaman ini terisi sendiri.",
            )
          : t("Reload the page to try again.", "Muat ulang halaman untuk mencoba lagi.")}
      </span>
    </div>
  );
}
