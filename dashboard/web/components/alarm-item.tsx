"use client";
import { t } from "@/lib/i18n";

export interface AlarmRow {
  id: number;
  /** Seconds from the start of the replay. */
  t: number;
  pred: string;
  src: string;
  dst: string;
}
export type TriageVerdict = "true_alarm" | "false_alarm" | "unsure";

/** IPv4 → a.b.c.* ; anything else is returned unchanged. */
export const maskIp = (ip: string) => ip.replace(/^(\d+\.\d+\.\d+)\.\d+$/, "$1.*");
const clock = (s: number) => [s / 3600, (s / 60) % 60, s % 60].map((v) => String(Math.floor(v)).padStart(2, "0")).join(":");

/** 04 §5: time (mono), guessed type (chip), masked IPs, three triage buttons. */
export function AlarmItem({ row, onTriage }: { row: AlarmRow; onTriage?: (v: TriageVerdict) => void }) {
  const buttons: [TriageVerdict, string][] = [
    ["true_alarm", t("Real attack", "Serangan nyata")],
    ["false_alarm", t("False alarm", "Alarm palsu")],
    ["unsure", t("Not sure", "Ragu")],
  ];
  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-line py-2.5 text-sm">
      <span className="num text-ink-3">{clock(row.t)}</span>
      <span className="rounded-ctl bg-panel-2 px-2 py-0.5 text-[12.5px] font-semibold text-ink">{row.pred}</span>
      <span className="num text-ink-2">
        {maskIp(row.src)} → {maskIp(row.dst)}
      </span>
      {onTriage && (
        <span className="ml-auto flex gap-1.5">
          {buttons.map(([v, label]) => (
            <button
              key={v}
              type="button"
              onClick={() => onTriage(v)}
              className="min-h-[44px] cursor-pointer rounded-ctl border border-line-2 px-2.5 text-[12.5px] font-semibold text-ink hover:bg-panel-2 md:min-h-8"
            >
              {label}
            </button>
          ))}
        </span>
      )}
    </li>
  );
}
