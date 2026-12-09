"use client";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";
import { StatusChip, STATUS_META, TONE_CLASS, type Status } from "./status-chip";

/**
 * 04 §5: 10-segment bar ("x of 10" per record), a small second line "per flow: y of 10" when `flowDet` exists,
 * missed records on the right. ICMP is always `insufficient`.
 * `det` and `flowDet` are ratios 0..1; `missed` is a record count.
 */
export function AttackBar({
  cls,
  det,
  flowDet,
  missed,
  status,
}: {
  cls: string;
  det: number;
  flowDet?: number | null;
  missed: number;
  status: Status;
}) {
  const { lang } = useLang();
  const st: Status = /icmp/i.test(cls) ? "insufficient" : status;
  const tone = TONE_CLASS[STATUS_META[st].tone];
  const filled = Math.round(det * 10);
  const x = fmt(det * 10, { digits: 1, lang });
  return (
    <div data-testid={`class-${cls}`} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 border-b border-line py-3 last:border-b-0 md:grid-cols-[9rem_1fr_auto_auto]">
      <span className="text-sm font-semibold text-ink">{cls}</span>
      <div className="col-span-2 order-last md:order-none md:col-span-1">
        <div role="img" aria-label={t(`${x} of 10 attacks caught`, `${x} dari 10 serangan tertangkap`)} className="flex gap-0.5">
          {Array.from({ length: 10 }, (_, i) => (
            <span key={i} className={`h-3 flex-1 rounded-sm ${i < filled ? tone.bar : "bg-line"}`} />
          ))}
        </div>
        <p className="m-0 mt-1 text-[12.5px] text-ink-2">
          {st === "insufficient" ? (
            t("Not scored: too few flows to judge.", "Tidak dinilai: flow terlalu sedikit.")
          ) : (
            t(`${x} of 10 caught`, `${x} dari 10 tertangkap`)
          )}
          {flowDet != null && st !== "insufficient" && (
            <span className="text-ink-3">
              {" · "}
              {t(`per flow: ${fmt(flowDet * 10, { digits: 1, lang })} of 10`, `per flow: ${fmt(flowDet * 10, { digits: 1, lang })} dari 10`)}
            </span>
          )}
        </p>
      </div>
      <span className="num text-right text-[12.5px] text-ink-3">
        {t(`${fmt(missed, { digits: 0, lang })} records missed`, `${fmt(missed, { digits: 0, lang })} record lolos`)}
      </span>
      <StatusChip status={st} size="sm" />
    </div>
  );
}
