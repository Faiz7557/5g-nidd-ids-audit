"use client";
import { createContext, createElement, useCallback, use, useContext, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import type { Lang } from "./format";

const LangCtx = createContext<{ lang: Lang; setLang: (l: Lang) => void }>({
  lang: "id",
  setLang: () => {},
});

export function LangProvider({ initial, children }: { initial: Lang; children: ReactNode }) {
  const [lang, setL] = useState<Lang>(initial);
  const router = useRouter();
  const setLang = useCallback(
    (l: Lang) => {
      document.cookie = `lang=${l}; path=/; max-age=31536000; samesite=lax`;
      document.documentElement.lang = l;
      setL(l);
      router.refresh(); // server components re-read the cookie
    },
    [router],
  );
  const value = useMemo(() => ({ lang, setLang }), [lang, setLang]);
  return createElement(LangCtx.Provider, { value }, children);
}

export const useLang = () => useContext(LangCtx);

/** t(en, id): picks the string for the current language. Call during render only. */
export function t(en: string, id: string): string {
  // use() may be called conditionally, unlike useContext.
  // eslint-disable-next-line react-hooks/rules-of-hooks
  return use(LangCtx).lang === "en" ? en : id;
}
