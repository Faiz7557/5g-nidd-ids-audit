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
  variant = "inline",
  columns = 2,
}: {
  options: SegOption<V>[];
  value: V;
  onChange: (v: V) => void;
  label: string;
  variant?: "inline" | "grid" | "stack";
  columns?: 2 | 3 | 4;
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

  if (variant === "grid") {
    return (
      <div
        role="radiogroup"
        aria-label={label}
        style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
        className="grid gap-0.5 rounded-ctl border border-line bg-rail p-0.5"
      >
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
              title={o.disabled ? o.reason : o.label}
              tabIndex={on ? 0 : -1}
              onClick={() => !o.disabled && onChange(o.value)}
              onKeyDown={(e) => onKey(e, i)}
              className={`min-h-[44px] truncate rounded-[6px] px-2 text-[12px] transition-colors lg:min-h-7 ${
                on
                  ? "bg-ink font-semibold text-ground"
                  : o.disabled
                    ? "cursor-not-allowed text-ink-3 line-through opacity-70"
                    : "cursor-pointer font-medium text-ink-2 hover:bg-panel/70 hover:text-ink"
              }`}
            >
              {o.label}
            </button>
          );
        })}
      </div>
    );
  }

  if (variant === "stack") {
    return (
      <div role="radiogroup" aria-label={label} className="flex flex-col gap-1">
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
              className={`flex min-h-[44px] items-center justify-between gap-2 rounded-ctl border px-2.5 text-left text-[12px] transition-colors lg:min-h-8 ${
                on
                  ? "border-ink bg-ink font-semibold text-ground"
                  : o.disabled
                    ? "cursor-not-allowed border-transparent bg-transparent text-ink-3 line-through opacity-70"
                    : "cursor-pointer border-line bg-panel font-medium text-ink-2 hover:border-line-2 hover:text-ink"
              }`}
            >
              <span className="truncate">{o.label}</span>
              <span
                aria-hidden="true"
                className={`h-1.5 w-1.5 shrink-0 rounded-full ${on ? "bg-ground" : "bg-transparent"}`}
              />
            </button>
          );
        })}
      </div>
    );
  }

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
