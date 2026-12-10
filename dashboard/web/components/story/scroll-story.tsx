"use client";
/*
 * Scroll story ported from the Glyph Fan Motion template (scene engine, eased scroll, pixel intro).
 * Content, cards, device and icons are new; all text and numbers come from the StoryModel.
 *
 * MIT License
 *
 * Copyright (c) 2026 Kedhareswer Naidu
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
import * as React from "react";
import Link from "next/link";
import { BadgeCheck, BellRing, BookOpen, ChevronDown, EyeOff, RadioTower, ShieldAlert, Tags, Timer, type LucideIcon } from "lucide-react";
import { Pill } from "@/components/pill";
import { STATUS_META } from "@/components/status-chip";
import type { Lang } from "@/lib/format";
import { t } from "@/lib/i18n";
import { BaseStationSvg } from "./base-station";
import { ICON_ORDER, PixelIcon } from "./pixel";
import { STORY_CSS } from "./story-css";
import type { Link as Lnk, Part, StoryModel, Tok } from "./story-data";

type Cache = Record<string, string>;

const PILE = [
  [-1.62, 0.99, -22], [-0.82, 0.93, -12], [0.0, 0.885, 6], [0.62, 0.955, 9],
  [1.3, 0.925, 18], [1.06, 1.0, 24], [0.3, 1.75, 0], [-0.3, 1.75, 0],
];
const SCATTER_WIDE = [
  [0.095, 0.585, -16], [0.29, 0.86, 13], [0.79, 0.25, -14], [0.69, 0.92, -9],
  [1.22, 0.85, 20], [0.2, 0.235, 12], [0.9, 0.58, 15], [-0.24, 0.9, -10],
];
const SCATTER_NARROW = [
  [0.17, 0.235, -12], [0.2, 0.83, 10], [0.83, 0.235, 12], [0.55, 1.0, 6],
  [1.4, 0.85, 20], [-0.4, 0.5, 12], [0.82, 0.84, -12], [-0.4, 0.9, -10],
];
const FAN_SLOT = [1, -1, -2, 3, -3, 2, 0, 4];

const CARD_ICON: Record<string, LucideIcon> = { BookOpen, EyeOff, Tags, BadgeCheck, RadioTower, Timer, ShieldAlert, BellRing };

const CHAPTERS = [
  { id: "reported", en: "99% illusion", idLabel: "Ilusi 99%" },
  { id: "leak", en: "Position leak", idLabel: "Bocoran posisi" },
  { id: "clean", en: "Clean labels", idLabel: "Label bersih" },
  { id: "site", en: "Other base station", idLabel: "BS lain" },
  { id: "ttl", en: "TTL shortcut", idLabel: "Jalan pintas TTL" },
  { id: "verdicts", en: "Verdict & next", idLabel: "Vonis & lanjut" },
] as const;

/* ---------------------------------------------------------------- helpers */

const clamp = (v: number, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (a: number, b: number, v: number) => {
  const t = clamp((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const ease = (t: number) => 1 - Math.pow(1 - clamp(t), 3);
const easeBack = (t: number) => {
  const c = 1.4, x = clamp(t) - 1;
  return 1 + (c + 1) * x * x * x + c * x * x;
};
const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

// Snappy ~2.8s intro so landing feels alive without making presenters wait.
const SCHEDULE = { pop0: 420, popStep: 36, morph0: 950, morphStep: 110, lead: 6 };
function schedule(chars: string[]) {
  const S = SCHEDULE;
  const nonSpace = chars.map((c, i) => (c === " " ? -1 : i)).filter((i) => i >= 0);
  const popAt: number[] = [], morphAt: number[] = [];
  nonSpace.forEach((ci, k) => {
    morphAt[ci] = S.morph0 + k * S.morphStep;
    popAt[ci] = k < S.lead ? S.pop0 + k * S.popStep : morphAt[ci] - S.lead * S.morphStep + 220;
  });
  chars.forEach((c, i) => {
    if (c === " ") {
      const prev = nonSpace.filter((j) => j < i).pop();
      popAt[i] = prev !== undefined ? morphAt[prev] + 40 : 0;
      morphAt[i] = popAt[i];
    }
  });
  return { popAt, morphAt, introEnd: Math.max(0, ...morphAt) + 350 };
}
function fanSlot(start: number, off: number) {
  return ((((start - off + 4) % 8) + 8) % 8) - 4;
}
const put = (el: HTMLElement, prop: string, v: string) => {
  const m: Cache = (el as unknown as { __ns?: Cache }).__ns || ((el as unknown as { __ns: Cache }).__ns = {});
  if (m[prop] === v) return;
  m[prop] = v;
  el.style.setProperty(prop, v);
};

function Aster({ h }: { h: number }) {
  return (
    <svg viewBox="0 0 24 24" style={{ height: h + "em", width: h + "em" }} aria-hidden="true">
      {[0, 30, 60, 90, 120, 150].map((a) => (
        <rect key={a} x="11" y="1.5" width="2" height="21" rx="1" fill="#f58ac9" transform={"rotate(" + a + " 12 12)"} />
      ))}
    </svg>
  );
}
function SentenceIcon({ tk }: { tk: Extract<Tok, { k: "ico" }> }) {
  const sz = { height: tk.h + "em", width: tk.h + "em" };
  if (tk.id === "aster") return <Aster h={tk.h} />;
  if (tk.id === "pixel") return <PixelIcon name="packet" />;
  const I = tk.id === "shield" ? ShieldAlert : BellRing;
  return <I style={sz} color={tk.id === "shield" ? "#a6cdf8" : "#f8d08f"} strokeWidth={1.75} aria-hidden="true" />;
}

/* ---------------------------------------------------------------- component */

const Parts = ({ parts }: { parts: Part[] }) => (
  <>
    {parts.map((p, i) =>
      p.href ? (
        <Link key={i} href={p.href} className="ns-lnk">
          {p.text}
        </Link>
      ) : (
        <React.Fragment key={i}>{p.text}</React.Fragment>
      ),
    )}
  </>
);

export function ScrollStory({ model: M, lang }: { model: StoryModel; lang: Lang }) {
  const rootRef = React.useRef(null as HTMLDivElement | null);
  const [chapter, setChapter] = React.useState(0);
  const [darkRail, setDarkRail] = React.useState(false);
  const chapterRef = React.useRef(0);
  const darkRailRef = React.useRef(false);
  const chars = React.useMemo(() => Array.from(M.headline), [M.headline]);
  const ST = React.useMemo(() => ({ ready: STATUS_META.ready, validate: STATUS_META.validate, not_ready: STATUS_META.not_ready }), []);

  React.useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const q = (s: string) => root.querySelector(s) as HTMLElement;
    const qa = (s: string) => Array.from(root.querySelectorAll(s)) as HTMLElement[];
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const intro = !reduce;

    const trackA = q(".ns-trackA"), stageA = q(".ns-stageA");
    const trackB = q(".ns-trackB"), trackC = q(".ns-trackC"), stageB = q(".ns-stageB");
    const cards = qa(".ns-card");
    const h1 = q(".ns-h1");
    const heroSub = q(".ns-herosub");
    const scrollCue = q(".ns-scrollcue");
    const slots = qa(".ns-slot");
    const plane = q(".ns-plane");
    const h2 = q(".ns-h2wrap");
    const chip = q(".ns-chip");
    const panel = q(".ns-panel");
    const dev = q(".ns-dev");
    const devScreen = q(".ns-devscreen");
    const skyText = q(".ns-skytext");
    const blackout = q(".ns-blackout");
    const line = q(".ns-line");
    const rings = qa(".ns-stageB .ns-ring");
    const lchars = qa(".ns-line .ns-c");
    const pops = qa(".ns-line [data-pop]");
    const layerA = q(".ns-layer[data-l='a']"), layerB = q(".ns-layer[data-l='b']");
    const subs = q(".ns-subs");
    const notesHead = q(".ns-nhead"), notesHead2 = q(".ns-nhead2");
    const notes = qa(".ns-note");
    const top = parseFloat(getComputedStyle(stageA).top) || 0;

    /* ---- layout metrics */
    let W = 0, H = 0, cw = 0, ch = 0, nw = 240, narrow = false;
    let startX = 0, distB = 1;
    const cx: number[] = [], pw: number[] = [];
    const measureLine = () => {
      const prev = line.style.transform;
      line.style.transform = "none";
      const lr = line.getBoundingClientRect();
      lchars.forEach((c, i) => {
        const r = c.getBoundingClientRect();
        cx[i] = r.left - lr.left + r.width / 2;
      });
      pops.forEach((p, i) => {
        const r = p.getBoundingClientRect();
        pw[i] = r.left - lr.left + r.width * 0.3;
      });
      const lineW = Math.max(lr.width, ...lchars.map((c) => c.getBoundingClientRect().right - lr.left));
      line.style.transform = prev;
      startX = W * 0.06;
      distB = Math.max(1, lineW + startX - W * 0.94);
      trackB.style.height = Math.round(H + distB * 1.45) + "px";
    };
    let subsBottom = 0, h2InitTop = 120;
    const measure = () => {
      const sr = stageA.getBoundingClientRect();
      const lift = parseFloat(h2.style.marginTop) || 0;
      subsBottom = subs.getBoundingClientRect().bottom - sr.top - lift;
      h2InitTop = h2.getBoundingClientRect().top - sr.top - lift;
      W = stageA.clientWidth;
      H = stageA.clientHeight;
      narrow = W < 700;
      cw = narrow ? Math.min(W * 0.28, H * 0.19) : Math.min(W * 0.16, H * 0.28, 270);
      ch = cw * (4 / 3);
      root.style.setProperty("--ns-cw", (cw * 1.15).toFixed(1) + "px");
      nw = narrow ? Math.min(W * 0.42, H * 0.23, 184) : Math.min(W * 0.21, H * 0.29, 268);
      root.style.setProperty("--ns-nw", nw.toFixed(1) + "px");
      measureLine();
      computeScatter();
    };
    const scat: number[][] = [];
    const computeScatter = () => {
      const SC = narrow ? SCATTER_NARROW : SCATTER_WIDE;
      const sr = stageA.getBoundingClientRect();
      const lift = parseFloat(h2.style.marginTop) || 0;
      const T = { l: 1e9, t: 1e9, r: -1e9, b: -1e9 };
      const add = (r: DOMRect) => {
        if (r.width < 1) return;
        T.l = Math.min(T.l, r.left - sr.left);
        T.r = Math.max(T.r, r.right - sr.left);
        T.t = Math.min(T.t, r.top - sr.top - lift);
        T.b = Math.max(T.b, r.bottom - sr.top - lift);
      };
      qa(".ns-h2 .ns-l > span").forEach((e) => add(e.getBoundingClientRect()));
      add(subs.getBoundingClientRect());
      const pad = 20;
      T.l -= pad; T.r += pad; T.t -= pad; T.b += pad;
      const navB = 14;
      const sc = 1 / 1.08, cwm = cw * 1.15 * sc, chm = ch * 1.15 * sc;
      SC.forEach((p, i) => {
        let x = p[0] * W, y = p[1] * H;
        const a = (Math.abs(p[2]) * Math.PI) / 180;
        const hw = (cwm * Math.cos(a) + chm * Math.sin(a)) / 2, hh = (cwm * Math.sin(a) + chm * Math.cos(a)) / 2;
        const onX = x + hw > 0 && x - hw < W;
        if (onX && y - hh < navB) y = navB + hh;
        if (x + hw > T.l && x - hw < T.r && y + hh > T.t && y - hh < T.b) {
          const dx = x < W / 2 ? T.l - hw - x : T.r + hw - x;
          const dy = y < (T.t + T.b) / 2 ? T.t - hh - y : T.b + hh - y;
          const upOk = y + dy - hh >= navB;
          if (Math.abs(dy) < Math.abs(dx) && (dy > 0 || upOk)) y += dy;
          else x += dx;
        }
        scat[i] = [x, y, p[2]];
      });
    };

    /* ---- headline slots */
    const meas = q(".ns-h1meas");
    let letterEm: number[] = [];
    const measureLetters = () => {
      const fs = parseFloat(getComputedStyle(meas).fontSize) || 1;
      letterEm = Array.from(meas.children).map((c) => (c as HTMLElement).getBoundingClientRect().width / fs);
    };
    const ICON_EM = 0.9;
    const slotState: number[] = chars.map(() => -1);
    const setSlot = (i: number, s: number, instant = false) => {
      if (slotState[i] === s) return;
      slotState[i] = s;
      const el = slots[i];
      const space = chars[i] === " ";
      el.classList.toggle("ns-now", instant);
      el.dataset.s = String(s);
      const w = space ? (s >= 1 ? letterEm[i] : 0) : s === 0 ? 0 : s === 1 ? ICON_EM : letterEm[i];
      el.style.width = (w || 0).toFixed(3) + "em";
    };
    const { popAt, morphAt, introEnd } = schedule(chars);
    const POP0 = SCHEDULE.pop0;

    /* ---- eased scroll */
    let sA = 0, sB = 0, sC = 0, first = true;
    const prog = (track: HTMLElement, units: number) => {
      const r = track.getBoundingClientRect();
      const span = Math.max(1, r.height - H);
      return clamp(-(r.top - top) / span) * units;
    };
    const UA = 7.4, UC = 4.2;
    const POS_W = [[0.23, 0.61, -2.5], [0.50, 0.63, 1.2], [0.77, 0.60, 2.5], [0.23, 0.66, -2.2], [0.50, 0.68, 1], [0.77, 0.65, 2.2]];
    const POS_N = [[0.26, 0.48, -2.5], [0.74, 0.51, 2.5], [0.50, 0.74, 1], [0.26, 0.50, -2], [0.74, 0.53, 2], [0.50, 0.75, 1]];
    const AT = [0.08, 0.28, 0.48, 2.45, 2.65, 2.85];

    let t0 = performance.now();
    let raf = 0, running = true, last = t0;
    const frame = (now: number) => {
      raf = requestAnimationFrame(frame);
      if (!running) return;
      const dt = Math.min(64, now - last);
      last = now;
      const t = intro ? now - t0 : 1e9;
      const k = reduce || first ? 1 : 1 - Math.pow(1 - 0.14, dt / 16.7);
      first = false;
      const ta = prog(trackA, UA), tb = prog(trackB, 1), tc = prog(trackC, UC);
      sA += (ta - sA) * k;
      sB += (tb - sB) * k;
      sC += (tc - sC) * k;
      if (Math.abs(ta - sA) < 1e-4) sA = ta;
      if (Math.abs(tb - sB) < 1e-5) sB = tb;
      if (Math.abs(tc - sC) < 1e-4) sC = tc;
      const u = sA;

      /* intro: plane, slots */
      if (t < introEnd + 100 || slotState.some((s) => s < 2)) {
        chars.forEach((c, i) => {
          const s = t >= morphAt[i] ? 2 : t >= popAt[i] ? 1 : 0;
          setSlot(i, c === " " ? (s >= 1 ? 2 : 0) : s, i === 0 && s === 1 && t < POP0 + 180);
        });
      }
      const pt = (t - 120) / 600;
      if (intro && pt > 0 && pt < 1) {
        const fs = parseFloat(getComputedStyle(h1).fontSize);
        const sr0 = stageA.getBoundingClientRect(), s0 = slots[0].getBoundingClientRect();
        const ex = s0.left - sr0.left + (ICON_EM * fs) / 2, ey = s0.top - sr0.top + s0.height / 2;
        const e = ease(pt);
        const p0 = [-0.08 * W, 0.66 * H], p1 = [0.42 * W, 0.12 * H], p2 = [0.05 * W, 0.62 * H], p3 = [ex, ey];
        const bz = (a: number, b: number, c: number, d: number, s: number) =>
          (1 - s) ** 3 * a + 3 * (1 - s) ** 2 * s * b + 3 * (1 - s) * s * s * c + s ** 3 * d;
        const x = bz(p0[0], p1[0], p2[0], p3[0], e), y = bz(p0[1], p1[1], p2[1], p3[1], e);
        const e2 = Math.min(1, e + 0.01);
        const x2 = bz(p0[0], p1[0], p2[0], p3[0], e2), y2 = bz(p0[1], p1[1], p2[1], p3[1], e2);
        const ang = (Math.atan2(y2 - y, x2 - x) * 180) / Math.PI;
        const sz = fs * 0.78;
        put(plane, "width", sz.toFixed(1) + "px");
        put(plane, "height", sz.toFixed(1) + "px");
        put(plane, "transform", "translate3d(" + (x - sz / 2).toFixed(1) + "px," + (y - sz / 2 + fs * 0.03).toFixed(1) + "px,0) rotate(" + (ang * (1 - smooth(0.8, 1, e))).toFixed(1) + "deg)");
        put(plane, "opacity", "1");
      } else put(plane, "opacity", "0");

      /* hero headline + subtitle + cue lift away cleanly */
      const out = Math.min(u, 0.9);
      const heroOp = (1 - smooth(0.14, 0.42, u)).toFixed(3);
      put(h1, "transform", "translate3d(0," + (-out * H * 0.95).toFixed(1) + "px,0)");
      put(h1, "opacity", heroOp);
      if (heroSub) {
        const subShow = intro ? smooth(introEnd - 450, introEnd, t) : 1;
        put(heroSub, "transform", "translate3d(-50%," + (-out * H * 0.85).toFixed(1) + "px,0)");
        put(heroSub, "opacity", (subShow * (1 - smooth(0.12, 0.38, u))).toFixed(3));
      }
      if (scrollCue) {
        const cueShow = intro ? smooth(introEnd - 300, introEnd + 150, t) : 1;
        put(scrollCue, "opacity", (cueShow * (1 - smooth(0.04, 0.22, u))).toFixed(3));
      }

      h2.classList.toggle("ns-on", u > 0.6 && u < 7.1);
      layerA.classList.toggle("ns-show", u > 0.65 && u < 2.35);
      layerB.classList.toggle("ns-show", u >= 2.35 && u < 4.1);

      /* cards: pile, scatter, fan (turning) */
      const e1 = ease(smooth(0.06, 1.0, u));
      const e2 = smooth(1.65, 2.45, u);
      const off = smooth(2.45, 3.95, u) * 3;
      const R = narrow ? Math.max(W * 0.8, (cw * 1.15 * 1.12) / 0.36) : Math.max(W * 0.64, cw * 3.8);
      const dA = (cw * 1.15 * 1.08) / R;
      const maxRise = Math.max(0, h2InitTop - 20);
      const rise = Math.min(maxRise, H * (narrow ? 0.1 : 0.14) * e2);
      put(h2, "margin-top", (-rise).toFixed(1) + "px");
      const arcTop = Math.max(H * (narrow ? 0.6 : 0.58) + ch * 0.5, subsBottom - rise + 22 + ch * 0.575);
      const cwm = cw * 1.15, chm = ch * 1.15;
      cards.forEach((el, i) => {
        const st = PILE[i];
        const it = intro ? easeBack((t - (340 + i * 55)) / 620) : 1;
        const px = W / 2 + st[0] * cw, py = st[1] * H + (1 - it) * H * 0.55, pr = st[2], ps = 1 / 1.15;
        const sc = scat[i];
        let x = mix(px, sc[0], e1), y = mix(py, sc[1], e1), r = mix(pr, sc[2], e1), s = mix(ps, 1 / 1.08, e1);
        const slot = fanSlot(FAN_SLOT[i], off);
        const th = slot * dA;
        const fx = W / 2 + R * Math.sin(th), fy = arcTop + R * (1 - Math.cos(th));
        x = mix(x, fx, e2);
        y = mix(y, fy, e2);
        r = mix(r, (th * 180) / Math.PI, e2);
        s = mix(s, 1, e2);
        put(el, "z-index", String(e2 > 0.5 ? 10 + Math.round((slot + 4) * 2) : 10 + i));
        put(el, "transform", "translate3d(" + (x - cwm / 2).toFixed(1) + "px," + (y - chm / 2).toFixed(1) + "px,0) rotate(" + r.toFixed(2) + "deg) scale(" + s.toFixed(4) + ")");
      });

      /* chip grows into sky panel, generous reading window, then dive into base station */
      const e3 = ease(smooth(4.1, 4.75, u));
      if (e3 > 0.0005) {
        const sr = stageA.getBoundingClientRect();
        const cr = chip.getBoundingClientRect();
        const L = mix(cr.left - sr.left, 0, e3), T = mix(cr.top - sr.top, 0, e3);
        const PW = mix(cr.width, W, e3), PH = mix(cr.height, H, e3);
        put(panel, "left", L.toFixed(1) + "px");
        put(panel, "top", T.toFixed(1) + "px");
        put(panel, "width", PW.toFixed(1) + "px");
        put(panel, "height", PH.toFixed(1) + "px");
        put(panel, "border-radius", mix(cr.height * 0.2, 0, smooth(0.6, 1, e3)).toFixed(1) + "px");
        put(panel, "opacity", "1");
        chip.classList.add("ns-gone");

        const A = 715 / 986;
        const SX = 0.108, SY = 0.065, SW = 0.845, SH = 0.462;
        const e4 = smooth(6.15, 7.05, u);
        const dh0 = PH * mix(0.76, 0.58, e3);
        const dw0 = dh0 * A;
        const dw1 = Math.max((W * 1.12) / SW, ((H * 1.12) / SH) * A);
        const dw = dw0 * Math.pow(dw1 / dw0, e4), dh = dw / A;
        const ax = mix(0.5, SX + SW / 2, e4), ay = mix(0.5, SY + SH / 2, e4);
        const sway = reduce ? 0 : Math.sin(now / 1400) * 2.5;
        const ry = (mix(-12, 12, smooth(4.5, 6.1, u)) + sway) * (1 - e4) * e3;
        put(dev, "width", dw.toFixed(1) + "px");
        put(dev, "height", dh.toFixed(1) + "px");
        put(dev, "transform", "translate3d(" + (PW / 2 - ax * dw).toFixed(1) + "px," + (PH / 2 - ay * dh).toFixed(1) + "px,0) rotateY(" + ry.toFixed(2) + "deg)");
        put(devScreen, "opacity", smooth(0.25, 0.8, e4).toFixed(3));
        skyText.classList.toggle("ns-on", u > 4.65 && u < 6.25);
        put(blackout, "opacity", smooth(6.95, 7.25, u).toFixed(3));
      } else {
        put(panel, "opacity", "0");
        chip.classList.remove("ns-gone");
        skyText.classList.remove("ns-on");
        put(blackout, "opacity", "0");
      }

      /* black scene: the sentence slides left comfortably */
      const tx = startX - sB * distB;
      put(line, "transform", "translate3d(" + tx.toFixed(1) + "px,-50%,0)");
      rings.forEach((rg, i) => put(rg, "transform", "translate3d(" + (tx * (0.18 + i * 0.07)).toFixed(1) + "px,0,0)"));
      const bTop = trackB.getBoundingClientRect().top - top;
      stageB.classList.toggle("ns-in", bTop < H * 0.14);
      if (bTop < H * 1.2 && bTop > -(H + distB * 1.45) - H) {
        const tail = smooth(0.86, 1, sB) * W * 0.32;
        lchars.forEach((c, i) => {
          const xs = cx[i] + tx - tail;
          const j = reduce ? 0 : smooth(W * 0.78, W * 1.02, xs);
          const o = reduce ? 1 : 1 - smooth(W * 0.90, W * 1.04, xs);
          const dy = (rnd(i) - 0.5) * 0.85 * j, rr = (rnd(i + 99) - 0.5) * 52 * j;
          put(c, "transform", j < 0.002 ? "none" : "translate3d(0," + dy.toFixed(3) + "em,0) rotate(" + rr.toFixed(1) + "deg)");
          put(c, "opacity", o.toFixed(3));
        });
        pops.forEach((p, i) => p.classList.toggle("ns-on", pw[i] + tx - tail < W * 0.92));
      }

      /* notes: verdict notes dwell clearly, then exit cleanly before recommendations arrive */
      const v = sC;
      notesHead.classList.toggle("ns-on", v > 0.04);
      const exit = ease(smooth(1.95, 2.45, v));
      put(notesHead, "transform", "translate3d(0," + (-exit * H * 1.1).toFixed(1) + "px,0)");
      notesHead2.classList.toggle("ns-on", v > 2.35);
      put(notesHead2, "transform", "translate3d(0," + ((1 - ease(smooth(2.3, 2.75, v))) * H * 0.28).toFixed(1) + "px,0)");
      const nh = nw * 1.16;
      const P = narrow ? POS_N : POS_W;
      notes.forEach((n, i) => {
        const qq = ease(smooth(AT[i], AT[i] + 0.5, v));
        const gone = i < 3 ? exit : 0;
        const x = P[i][0] * W - nw / 2, y = P[i][1] * H - nh / 2 + (1 - qq) * H * 0.75 - gone * H * 1.15;
        const z = -(1 - qq) * 800;
        put(n, "transform", "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px," + z.toFixed(0) + "px) rotateX(" + ((1 - qq) * 48).toFixed(2) + "deg) rotate(" + (P[i][2] + (1 - qq) * (i % 2 ? 20 : -18)).toFixed(2) + "deg)");
        put(n, "opacity", clamp(qq * 4).toFixed(3));
      });

      /* chapter indicator + rail theme */
      const cTop = trackC.getBoundingClientRect().top - top;
      const curChapter = cTop < H * 0.2 ? 5 : bTop < H * 0.2 ? 4 : u >= 4.1 ? 3 : u >= 2.3 ? 2 : u >= 0.6 ? 1 : 0;
      const dark = cTop < H * 0.2 || bTop < H * 0.2 || u >= 6.8;
      if (curChapter !== chapterRef.current) {
        chapterRef.current = curChapter;
        setChapter(curChapter);
      }
      if (dark !== darkRailRef.current) {
        darkRailRef.current = dark;
        setDarkRail(dark);
      }
    };

    const onResize = () => {
      measure();
      measureLetters();
      chars.forEach((_, i) => {
        const s = slotState[i];
        slotState[i] = -1;
        setSlot(i, s < 0 ? 0 : s, true);
      });
    };
    measure();
    measureLetters();
    if (!intro) chars.forEach((_, i) => setSlot(i, 2, true));
    else chars.forEach((_, i) => setSlot(i, 0, true));
    t0 = performance.now();
    raf = requestAnimationFrame(frame);

    const ro = new ResizeObserver(onResize);
    ro.observe(stageA);
    const io = new IntersectionObserver((es) => {
      running = es.some((e) => e.isIntersecting);
      last = performance.now();
    });
    io.observe(root);
    const fonts = (document as unknown as { fonts?: { ready?: Promise<unknown> } }).fonts;
    if (fonts && fonts.ready) fonts.ready.then(onResize);
    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      io.disconnect();
    };
  }, [chars, M.sentence]);

  /* ---------------------------------------------------------------- render */
  const word = (s: string, tone: "w" | "g", key: string) => (
    <span key={key} className={"ns-w " + (tone === "g" ? "ns-gw" : "ns-ww")}>
      {Array.from(s).map((c, i) => (
        <span key={i} className="ns-c">
          {c === " " ? "\u00a0" : c}
        </span>
      ))}
    </span>
  );
  const D = (d: number) => ({ ["--d" as string]: d }) as React.CSSProperties;
  const cta = (l: Lnk) => (l.href ? <Pill href={l.href}>{l.label}</Pill> : null);
  let d = 0;

  const jumpTo = (id: string) => {
    const el = document.getElementById(id);
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  };

  return (
    <div ref={rootRef} className="ns-root" data-testid="story-scroll">
      <style>{STORY_CSS}</style>

      {/* Chapter rail on desktop */}
      <nav aria-label={t("Story chapters", "Bab cerita")} className={`ns-rail ${darkRail ? "ns-rail-dark" : ""}`}>
        {CHAPTERS.map((c, idx) => (
          <button
            key={c.id}
            type="button"
            aria-label={lang === "en" ? c.en : c.idLabel}
            aria-current={chapter === idx ? "true" : undefined}
            title={lang === "en" ? c.en : c.idLabel}
            onClick={() => jumpTo(c.id)}
          />
        ))}
      </nav>

      {/* anchors for #reported ... #verdicts */}
      <section className="ns-trackA" data-tour="ladder" aria-label={t("Score ladder, story mode", "Tangga skor, mode cerita")}>
        {[
          ["reported", 0],
          ["leak", 0.95],
          ["labels", 1.55],
          ["clean", 3.1],
          ["site", 5.35],
        ].map(([id, u]) => (
          <span key={id} id={id as string} className="ns-anchor" style={{ top: `calc(var(--ns-h) * ${u})` }} />
        ))}
        <div className="ns-stageA">
          <h1 className="ns-h1" aria-label={M.headline}>
            <span className="ns-h1row" aria-hidden="true">
              {chars.map((c, i) => {
                const ni = chars.slice(0, i).filter((x) => x !== " ").length;
                return (
                  <span key={i} className="ns-slot" data-s="0">
                    {c !== " " && (
                      <span className="ns-ic">
                        <PixelIcon name={ICON_ORDER[ni % ICON_ORDER.length]} />
                      </span>
                    )}
                    <span className="ns-ch">{c === " " ? " " : c}</span>
                  </span>
                );
              })}
            </span>
            <span className="ns-h1meas" aria-hidden="true">
              {chars.map((c, i) => (
                <span key={i}>{c === " " ? " " : c}</span>
              ))}
            </span>
          </h1>
          <p className="ns-herosub">{M.subtitle}</p>
          <span className="ns-scrollcue" aria-hidden="true">
            <ChevronDown size={14} />
            {t("Scroll to explore", "Gulir untuk menelusuri")}
          </span>
          <span className="ns-plane" aria-hidden="true">
            <PixelIcon name="packet" />
          </span>

          {M.cards.map((c, i) => {
            const Icon = CARD_ICON[c.icon] ?? BookOpen;
            return (
              <figure key={i} className="ns-card" data-tone={c.tone} data-card={c.id} aria-hidden="true">
                <span className="ns-cico">
                  <Icon size="100%" strokeWidth={1.75} aria-hidden="true" />
                </span>
                <figcaption className="ns-ctitle">{c.title}</figcaption>
                <span className="ns-cval">{c.value}</span>
                {c.tag && <span className="ns-ctag">{c.tag}</span>}
              </figure>
            );
          })}

          <div className="ns-h2wrap">
            <h2 className="ns-h2">
              {M.h2.map((lineSegs, li) => (
                <span key={li} className="ns-l">
                  {lineSegs.map((sg, si) =>
                    sg.chip ? (
                      <React.Fragment key={si}>
                        <span className="ns-rv ns-chip" style={D(d++)} aria-hidden="true">
                          <span className="ns-sky" />
                          <span className="ns-bs">
                            <BaseStationSvg />
                          </span>
                        </span>{" "}
                      </React.Fragment>
                    ) : (
                      <React.Fragment key={si}>
                        <span className={"ns-rv" + (sg.g ? " ns-g" : "")} style={D(d++)}>
                          {sg.s}
                        </span>{" "}
                      </React.Fragment>
                    ),
                  )}
                </span>
              ))}
            </h2>
            <div className="ns-subs ns-rv" style={D(d++)}>
              <div className="ns-layer" data-l="a">
                <p className="ns-sub">
                  <Parts parts={M.layerA.parts} />
                </p>
                {cta(M.layerA.cta)}
              </div>
              <div className="ns-layer" data-l="b">
                <span className="ns-ltitle">{M.layerB.title}</span>
                <span className="ns-big num">{M.layerB.value}</span>
                <p className="ns-sub">{M.layerB.body}</p>
                {cta(M.layerB.cta)}
              </div>
            </div>
          </div>

          <div className="ns-panel" aria-hidden="true">
            <span className="ns-sky" />
            <div className="ns-devwrap">
              <div className="ns-dev">
                <BaseStationSvg />
                <span className="ns-devscreen" />
              </div>
            </div>
          </div>
          <div className="ns-skytext">
            <p className="ns-st1">
              <span className="ns-blk ns-g2">{M.sky.line1[0].text}</span>
              <span className="ns-blk">
                <Parts parts={M.sky.line1.slice(1)} />
              </span>
            </p>
            <p className="ns-st2">
              <span className="ns-blk ns-g2">{M.sky.line2[0].text}</span>
              <span className="ns-blk">
                <Parts parts={M.sky.line2.slice(1)} />
              </span>
              <span className="ns-blk">
                <small>{M.sky.note}</small>
              </span>
            </p>
          </div>
          <div className="ns-blackout" />
        </div>
      </section>

      <section className="ns-trackB">
        <span id="ttl" className="ns-anchor" style={{ top: 0 }} />
        <div className="ns-stageB">
          <span className="ns-eyebrow">{t("05 · TTL shortcut", "05 · Jalan pintas TTL")}</span>
          {[0, 1, 2, 3].map((i) => (
            <span key={i} className="ns-ring" style={{ ["--i" as string]: i } as React.CSSProperties} />
          ))}
          <p className="ns-line" role="img" aria-label={M.sentenceText}>
            {M.sentence.map((tk, i) => {
              if (tk.k === "w") return [word(tk.s, tk.t, "w" + i), " "];
              if (tk.k === "ico")
                return [
                  <span key={"i" + i} className="ns-pop ns-icon" data-pop="" style={{ height: tk.h + "em", ["--dy" as string]: (tk.dy || 0) + "em" } as React.CSSProperties}>
                    <SentenceIcon tk={tk} />
                  </span>,
                  " ",
                ];
              return [
                <span key={"k" + i} className="ns-stkgroup" style={{ width: tk.w + "em" }}>
                  {tk.items.map((it, j) => (
                    <span key={j} className="ns-stkpos" style={{ left: it.x + "em", top: "calc(50% + " + it.y + "em)" }}>
                      <span className="ns-stk" data-pop="" style={{ ["--r" as string]: it.r + "deg", background: it.c } as React.CSSProperties}>
                        {it.s}
                      </span>
                    </span>
                  ))}
                </span>,
                " ",
              ];
            })}
          </p>
          {M.ttlCta.href && (
            <Link className="ns-pill ns-ttlcta" href={M.ttlCta.href}>
              {M.ttlCta.label} <b aria-hidden="true">→</b>
            </Link>
          )}
        </div>
      </section>

      <section className="ns-trackC" data-tour="verdicts">
        <span id="verdicts" className="ns-anchor" style={{ top: 0 }} />
        <div className="ns-stageC">
          <span className="ns-ring ns-ringC" style={{ ["--i" as string]: 1 } as React.CSSProperties} />
          <h2 className="ns-nhead">
            <span className="ns-l">
              {M.verdictHead.map((sg, i) => (
                <React.Fragment key={i}>
                  <span className={"ns-rv" + (sg.g ? " ns-gw3" : "")} style={D(i)}>
                    {sg.s}
                  </span>{" "}
                </React.Fragment>
              ))}
            </span>
          </h2>
          <div className="ns-nhead2">
            <h2>{M.recsHead}</h2>
            <div className="ns-ctarow">
              {M.recsCta.href && (
                <Link className="ns-pill" href={M.recsCta.href} data-testid="story-start-tour">
                  {M.recsCta.label} <b aria-hidden="true">→</b>
                </Link>
              )}
              {M.recsSecondaryCta.href && (
                <Link className="ns-pill ns-pill-ghost" href={M.recsSecondaryCta.href} data-testid="story-open-dashboard">
                  {M.recsSecondaryCta.label}
                </Link>
              )}
            </div>
          </div>
          {M.notes.map((n) => {
            const Icon = ST[n.status].icon;
            return (
              <figure key={n.status} className="ns-note" data-note={n.status} style={{ ["--nc" as string]: n.c } as React.CSSProperties}>
                <span className="ns-nstat">
                  <Icon size={18} aria-hidden="true" />
                  {ST[n.status].label[lang]}
                </span>
                <span className="ns-nnum">{n.count}</span>
                <figcaption>{n.sub}</figcaption>
              </figure>
            );
          })}
          {M.recs.map((r, i) => (
            <figure key={i} className="ns-note" data-note={"rec" + (i + 1)} style={{ ["--nc" as string]: ["#8fc3f2", "#f5a861", "#9de57c"][i] } as React.CSSProperties}>
              <blockquote>{r}</blockquote>
              <figcaption>
                <span className="ns-av">{i + 1}</span>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>
    </div>
  );
}
