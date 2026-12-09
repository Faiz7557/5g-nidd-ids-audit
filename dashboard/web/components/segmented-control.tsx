"use client";
import { useRef, type KeyboardEvent } from "react";

export interface SegOption<V extends string> {
  value: V;
  label: string;
  disabled?: boolean;
  /** Tooltip shown on a disabled option. */
  reason?: string;
}

/** 04 §5: radiogroup with arrow-key navigation (roving tabindex). Disabled options stay visible with a reason tooltip. */
export function SegmentedControl<V extends string>({
  options,
  value,
  onChange,
  label,
}: {
  options: SegOption<V>[];
  value: V;
  onChange: (v: V) => void;
  label: string;
}) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);

  const move = (from: number, dir: 1 | -1) => {
    for (let k = 1; k <= options.length; k++) {
      const i = (from + dir * k + options.length * k) % options.length;
      if (!options[i].disabled) {
        onChange(options[i].value);
        refs.current[i]?.focus();
        return;
      }
    }
  };
  const onKey = (e: KeyboardEvent, i: number) => {
    if (e.key === "ArrowRight" || e.key === "ArrowDown") move(i, 1);
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") move(i, -1);
    else return;
    e.preventDefault();
  };

  return (
    <div role="radiogroup" aria-label={label} className="inline-flex self-start overflow-hidden rounded-ctl border border-line-2">
      {options.map((o, i) => {
        const on = o.value === value;
        return (
          <button
            key={o.value}
            ref={(el) => {
              refs.current[i] = el;
            }}
            type="button"
            role="radio"
            aria-checked={on}
            aria-disabled={o.disabled || undefined}
            title={o.disabled ? o.reason : undefined}
            tabIndex={on ? 0 : -1}
            onClick={() => !o.disabled && onChange(o.value)}
            onKeyDown={(e) => onKey(e, i)}
            className={`min-h-[44px] px-3 text-[12.5px] font-semibold md:min-h-8 ${
              on ? "bg-ink text-ground" : o.disabled ? "cursor-not-allowed text-ink-3 line-through" : "cursor-pointer text-ink-2 hover:text-ink"
            }`}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
