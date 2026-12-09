"use client";
import Link from "next/link";
import { t } from "@/lib/i18n";
import { StatusChip, type Status } from "./status-chip";

/** 04 §5: gate name, chip, one sentence (≤ 20 words), "see evidence" link. */
export function GateRow({ gate, status, why, evidenceHref }: { gate: string; status: Status; why: string; evidenceHref: string }) {
  return (
    <div
      data-testid={`gate-${gate.split(" ")[0]}`}
      className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-line py-3 last:border-b-0"
    >
      <span className="w-full text-sm font-semibold text-ink md:w-48">{gate}</span>
      <StatusChip status={status} />
      <p className="m-0 min-w-0 flex-1 basis-60 text-sm text-ink-2">{why}</p>
      <Link href={evidenceHref} className="inline-flex min-h-[44px] items-center text-[12.5px] font-semibold text-ink underline md:min-h-0">
        {t("See evidence", "Lihat bukti")}
      </Link>
    </div>
  );
}
