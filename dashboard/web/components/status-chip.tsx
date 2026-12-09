"use client";
import { CircleCheck, CircleDashed, EyeOff, Info, OctagonX, TriangleAlert, type LucideIcon } from "lucide-react";
import { useLang } from "@/lib/i18n";

export type Status = "ready" | "validate" | "not_ready" | "pass" | "warn" | "fail" | "leak" | "na" | "insufficient" | "info";
export type Tone = "pass" | "warn" | "fail" | "leak" | "na" | "info";

/** 04 §2: every status is colour + icon + word. */
export const STATUS_META: Record<Status, { icon: LucideIcon; label: { id: string; en: string }; tone: Tone }> = {
  ready: { icon: CircleCheck, label: { id: "Siap", en: "Ready" }, tone: "pass" },
  pass: { icon: CircleCheck, label: { id: "Lolos", en: "Pass" }, tone: "pass" },
  validate: { icon: TriangleAlert, label: { id: "Validasi dulu", en: "Validate first" }, tone: "warn" },
  warn: { icon: TriangleAlert, label: { id: "Waspada", en: "Caution" }, tone: "warn" },
  not_ready: { icon: OctagonX, label: { id: "Tidak siap", en: "Not ready" }, tone: "fail" },
  fail: { icon: OctagonX, label: { id: "Gagal", en: "Fail" }, tone: "fail" },
  leak: { icon: EyeOff, label: { id: "Bocoran", en: "Leak" }, tone: "leak" },
  na: { icon: CircleDashed, label: { id: "Tidak bisa dinilai", en: "Not assessable" }, tone: "na" },
  insufficient: { icon: CircleDashed, label: { id: "Tidak cukup data", en: "Not enough data" }, tone: "na" },
  info: { icon: Info, label: { id: "Estimasi", en: "Estimate" }, tone: "info" },
};

/** Static class maps so Tailwind can see every class. chip = soft background + -ink text; edge = 2 px status border; bar = solid fill. */
export const TONE_CLASS: Record<Tone, { chip: string; edge: string; bar: string; text: string }> = {
  pass: { chip: "bg-pass-soft text-pass-ink", edge: "border-pass", bar: "bg-pass", text: "text-pass-ink" },
  warn: { chip: "bg-warn-soft text-warn-ink", edge: "border-warn", bar: "bg-warn", text: "text-warn-ink" },
  fail: { chip: "bg-fail-soft text-fail-ink", edge: "border-fail", bar: "bg-fail", text: "text-fail-ink" },
  leak: { chip: "bg-leak-soft text-leak-ink", edge: "border-leak", bar: "bg-leak", text: "text-leak-ink" },
  na: { chip: "bg-na-soft text-na-ink", edge: "border-na", bar: "bg-na", text: "text-na-ink" },
  info: { chip: "bg-info-soft text-info-ink", edge: "border-info", bar: "bg-info", text: "text-info-ink" },
};

const SIZE = {
  sm: "h-6 px-2 text-xs gap-1",
  md: "h-8 px-2.5 text-[12.5px] gap-1.5",
  lg: "h-10 px-3.5 text-base gap-2",
} as const;
const ICON = { sm: 13, md: 15, lg: 20 } as const;

export function StatusChip({ status, label, size = "md" }: { status: Status; label?: string; size?: keyof typeof SIZE }) {
  const { lang } = useLang();
  const m = STATUS_META[status];
  const Icon = m.icon;
  return (
    <span
      data-testid="status-chip"
      data-status={status}
      className={`inline-flex items-center self-start whitespace-nowrap rounded-ctl font-semibold ${TONE_CLASS[m.tone].chip} ${SIZE[size]}`}
    >
      <Icon size={ICON[size]} aria-hidden="true" />
      {label ?? m.label[lang]}
    </span>
  );
}
