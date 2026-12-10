// Pure mapping from API data to the story (03 §3.2). No research number is typed here: every figure
// comes from `illusion` (GET /illusion) or `counts` (GET /readiness/all). Copy is bilingual via `tr`,
// which has the same signature as t(en, id) but takes the language from the prop so it also works outside React.
import { fmt, type Lang } from "@/lib/format";

export type Bi = { id: string; en: string };
export type Val = { label: Bi; value: number; run_key: string | null; unit?: string };
export type Pt = { x: string | number; y: number; run_key: string | null };
export type Chart = { kind: string; series: { name: string; points: Pt[]; ceiling?: number }[] };
export const STEP_IDS = ["reported", "leak", "labels", "clean", "site", "ttl"] as const;
export type StepId = (typeof STEP_IDS)[number];
export type Step = {
  n: number;
  id: StepId;
  title: Bi;
  before: Val | null;
  after: Val;
  extra: Val[];
  unit: string;
  note: Bi | null;
  source: string;
  chart: Chart | null;
  finding: string | null;
};
export type IllusionData = { steps: Step[] };
export type VerdictCounts = { ready: number; validate: number; not_ready: number };

const tone = (n: number) => Math.min(5, n) as 0 | 1 | 2 | 3 | 4 | 5;

export function fmtVal(v: number | null, unit: string, lang: Lang): string {
  if (unit === "f1") return fmt(v, { digits: 4, lang });
  if (unit === "per_hour") return `${fmt(v, { digits: 1, lang })}${lang === "en" ? "/h" : "/jam"}`;
  return fmt(v, { pct: true, digits: 2, lang }); // acc, pct
}

/** Run keys hold "|", so they are encoded in the URL. null = no evidence page (reference card). */
export const evidenceHref = (key: string | null): string | null => (key ? `/evidence/${encodeURIComponent(key)}` : null);

export function stepOf(data: IllusionData, id: StepId): Step {
  const s = data.steps.find((x) => x.id === id);
  if (!s) throw new Error(`illusion step missing: ${id}`);
  return s;
}

const vu = (v: Val, s: Step) => v.unit ?? s.unit;

/** Header line of a ladder card: big value + the change. TTL always shows both sides (01 §8). */
export function stepSummary(s: Step, lang: Lang): { value: string; delta: string } {
  const tr = (en: string, id: string) => (lang === "en" ? en : id);
  const parts: string[] = [];
  if (s.before) parts.push(`${fmtVal(s.before.value, vu(s.before, s), lang)} → ${fmtVal(s.after.value, vu(s.after, s), lang)}`);
  const hours = s.extra.filter((e) => e.unit === "per_hour");
  if (hours.length === 2) parts.push(`${tr("false alarms", "alarm palsu")} ${fmtVal(hours[0].value, "per_hour", lang)} → ${fmtVal(hours[1].value, "per_hour", lang)}`);
  for (const e of s.extra) if (e.unit === "pct") parts.push(`${e.label[lang]}: ${fmtVal(e.value, "pct", lang)}`);
  return { value: fmtVal(s.after.value, s.unit, lang), delta: parts.join(" · ") };
}

// ---------------------------------------------------------------- charts for card mode

const MODEL_NAME: Record<string, string> = { dt: "DT", rf: "RF", xgb: "XGBoost" };
const mean = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length;

export type ChartSpec =
  | { kind: "bar"; categories: string[]; values: number[]; unit: "pct"; aria: string }
  | { kind: "dot"; categories: string[]; seeds: { name: string; values: (number | null)[] }[]; mean?: (number | null)[]; unit: "score"; aria: string }
  | {
      kind: "seeds";
      slope: { labels: [string, string]; series: { name: string; values: [number, number] }[] };
      dot: Extract<ChartSpec, { kind: "dot" }>;
      aria: string;
    }
  | { kind: "pair"; categories: string[]; values: number[]; alarms: { label: string; value: string }[]; aria: string };

export function chartSpec(s: Step, lang: Lang): ChartSpec | null {
  const tr = (en: string, id: string) => (lang === "en" ? en : id);
  const c = s.chart;
  if (!c) return null;
  const pct = (y: number) => y * 100;
  if (s.id === "leak")
    return {
      kind: "bar",
      categories: c.series[0].points.map((p) => String(p.x)),
      values: c.series[0].points.map((p) => pct(p.y)),
      unit: "pct",
      aria: tr("Accuracy from position columns alone", "Akurasi dari kolom posisi saja"),
    };
  if (s.id === "labels") {
    const p = c.series[0].points[0];
    return {
      kind: "bar",
      categories: [s.before?.label[lang] ?? "", String(p.x)],
      values: [pct(c.series[0].ceiling ?? s.before?.value ?? 0), pct(p.y)],
      unit: "pct",
      aria: tr("Model accuracy next to the ceiling set by wrong labels", "Akurasi model di samping batas akibat label salah"),
    };
  }
  if (s.id === "clean") {
    const cats: Record<string, string> = { P1: tr("Random split", "Pembagian acak"), P2pola: tr("By pattern", "Per pola"), P2flow: tr("By flow", "Per flow") };
    const names = [tr("With ICMP", "Dengan ICMP"), tr("Without ICMP", "Tanpa ICMP")];
    return {
      kind: "dot",
      categories: c.series[0].points.map((p) => cats[String(p.x)] ?? String(p.x)),
      seeds: c.series.map((se, i) => ({ name: names[i] ?? se.name, values: se.points.map((p) => p.y) })),
      unit: "score",
      aria: tr("Score by way of splitting the data, with and without ICMP", "Skor menurut cara membagi data, dengan dan tanpa ICMP"),
    };
  }
  if (s.id === "site") {
    const where: Record<string, string> = { lab: tr("lab", "lab"), other_bs: tr("other BS", "BS lain") };
    const cats: string[] = [];
    const cells: Record<string, number[]> = {};
    for (const se of c.series)
      for (const x of ["lab", "other_bs"]) {
        const ys = se.points.filter((p) => p.x === x).map((p) => p.y);
        if (!ys.length) continue;
        const k = `${MODEL_NAME[se.name] ?? se.name}, ${where[x]}`;
        cats.push(k);
        cells[k] = ys;
      }
    const nSeeds = Math.max(...cats.map((k) => cells[k].length));
    const slope = c.series
      .map((se) => {
        const a = se.points.filter((p) => p.x === "lab").map((p) => p.y);
        const b = se.points.filter((p) => p.x === "other_bs").map((p) => p.y);
        return a.length && b.length ? { name: MODEL_NAME[se.name] ?? se.name, values: [mean(a), mean(b)] as [number, number] } : null;
      })
      .filter((x): x is { name: string; values: [number, number] } => x !== null);
    return {
      kind: "seeds",
      slope: { labels: [where.lab, where.other_bs], series: slope },
      dot: {
        kind: "dot",
        categories: cats,
        seeds: Array.from({ length: nSeeds }, (_, i) => ({ name: `seed ${i}`, values: cats.map((k) => cells[k][i] ?? null) })),
        mean: cats.map((k) => mean(cells[k])),
        unit: "score",
        aria: tr("Score per seed in the lab and at the other base station", "Skor per seed di lab dan di BS lain"),
      },
      aria: tr("Score drops when the model moves to another base station", "Skor turun saat model pindah ke BS lain"),
    };
  }
  if (s.id === "ttl") {
    const pts = c.series[0].points;
    const w = (x: string | number) => (x === "with_ttl" ? tr("With TTL", "Dengan TTL") : tr("Without TTL/hops", "Tanpa TTL/hop"));
    const hours = s.extra.filter((e) => e.unit === "per_hour");
    return {
      kind: "pair",
      categories: pts.map((p) => w(p.x)),
      values: pts.map((p) => pct(p.y)),
      alarms: hours.map((e, i) => ({ label: w(i === 0 ? "with_ttl" : "without_ttl"), value: fmtVal(e.value, "per_hour", lang) })),
      aria: tr("SYN Flood caught and false alarms per hour, with and without TTL", "SYN Flood tertangkap dan alarm palsu per jam, dengan dan tanpa TTL"),
    };
  }
  return null;
}

// ---------------------------------------------------------------- story model

export type Link = { label: string; href: string | null };
export type Part = { text: string; href?: string | null; g?: boolean };
export type Seg = { s: string; g?: boolean; chip?: boolean };
export type Tok =
  | { k: "w"; s: string; t: "w" | "g" }
  | { k: "ico"; id: "aster" | "pixel" | "shield" | "bell"; h: number; dy?: number }
  | { k: "stk"; w: number; items: { s: string; c: string; x: number; y: number; r: number }[] };
export type PileCard = { id: string; title: string; value: string; tone: 0 | 1 | 2 | 3 | 4 | 5; icon: string; tag: string | null };
export type Note = { status: "ready" | "validate" | "not_ready"; count: string; sub: string; c: string };

export interface StoryModel {
  headline: string;
  subtitle: string;
  pct0: string;
  h2: Seg[][];
  layerA: { parts: Part[]; cta: Link };
  layerB: { title: string; value: string; body: string; cta: Link };
  sky: { line1: Part[]; line2: Part[]; note: string };
  sentence: Tok[];
  sentenceText: string;
  ttlCta: Link;
  cards: PileCard[];
  verdictHead: Seg[];
  notes: Note[];
  recsHead: string;
  recs: string[];
  recsCta: Link;
  recsSecondaryCta: Link;
}

const PINK = "#f4a3ef", PEACH = "#f8d08f";
const NOTE_C = { ready: "#9de57c", validate: "#f6e37a", not_ready: "#f29ad8" } as const;
const stkW = (s: string) => Math.ceil(s.length * 0.23 + 0.8);

export const FALLBACK_CARDS = 8;

export function buildStory(data: IllusionData, counts: VerdictCounts, lang: Lang): StoryModel {
  const tr = (en: string, id: string) => (lang === "en" ? en : id);
  const S = (id: StepId) => stepOf(data, id);
  const rep = S("reported"), leak = S("leak"), labels = S("labels"), clean = S("clean"), site = S("site"), ttl = S("ttl");
  const f = (v: Val, s: Step) => fmtVal(v.value, vu(v, s), lang);
  const pct0 = fmt(rep.after.value, { pct: true, digits: 0, lang });
  const ev = (label?: string): Link => ({ label: label ?? tr("See evidence", "Lihat bukti"), href: null });

  // scene 2 (I-A headline) and its two text layers
  const h2: Seg[][] = [
    [{ s: tr(`The ${pct0} score`, `Skor ${pct0}`), g: true }, { s: tr("rests on", "bertumpu pada") }, { s: "", chip: true }, { s: tr("position markers", "penanda posisi") }],
    [{ s: tr("that hide", "yang menutupi"), g: true }, { s: tr("wrong labels", "label salah") }],
  ];
  const layerA = {
    parts: [
      { text: tr("Seq and Offset alone reach ", "Seq dan Offset saja sudah mencapai ") },
      { text: f(leak.after, leak), href: evidenceHref(leak.after.run_key) },
      { text: tr(". Without that leak, the original data ceiling is ", ". Tanpa bocoran itu, batas data asli hanya ") },
      { text: f(labels.before!, labels), href: null },
      { text: tr("; XGBoost gets ", "; XGBoost mendapat ") },
      { text: f(labels.after, labels), href: evidenceHref(labels.after.run_key) },
      { text: "." },
    ] as Part[],
    cta: { ...ev(), href: evidenceHref(leak.after.run_key) },
  };
  const layerB = {
    title: clean.title[lang],
    value: f(clean.after, clean),
    body: clean.note?.[lang] ?? "",
    cta: { ...ev(), href: evidenceHref(clean.after.run_key) },
  };

  // scene 4: dive into the base station
  const sf = site.extra.find((e) => e.unit === "pct");
  const sky = {
    line1: [
      { text: tr("Deploy to another base station", "Saat pindah ke base station lain"), g: true },
      { text: `${f(site.before!, site)} → ${f(site.after, site)}`, href: evidenceHref(site.after.run_key) },
    ] as Part[],
    line2: [
      { text: tr("One attack slips right through: SYN Flood per flow caught", "Satu serangan lolos nyaris utuh: SYN Flood per flow tertangkap"), g: true },
      { text: sf ? fmtVal(sf.value, "pct", lang) : "–", href: evidenceHref(sf?.run_key ?? null) },
    ] as Part[],
    note: tr("(different session, recording day, and attacker device)", "(sesi, hari rekam, dan perangkat penyerang juga berbeda)"),
  };

  // scene 5: the two-sided TTL sentence (01 §8: caught attacks AND extra false alarms)
  const hours = ttl.extra.filter((e) => e.unit === "per_hour");
  const det = `${f(ttl.before!, ttl)} → ${f(ttl.after, ttl)}`;
  const alarms = hours.length === 2 ? `${fmtVal(hours[0].value, "per_hour", lang)} → ${fmtVal(hours[1].value, "per_hour", lang)}` : "";
  const W = (s: string, t: "w" | "g"): Tok => ({ k: "w", s, t });
  const stk = (s: string, c: string, r: number): Tok => ({ k: "stk", w: stkW(s), items: [{ s, c, x: 0, y: 0, r }] });
  const sentence: Tok[] = lang === "en"
    ? [W("Dropping", "g"), W("TTL", "w"), W("and", "g"), W("hops", "w"), { k: "ico", id: "shield", h: 0.9 }, W("catches", "g"), W("SYN Flood", "w"), stk(det, PINK, -5),
       W("but", "g"), W("false alarms", "w"), { k: "ico", id: "bell", h: 0.9 }, W("rise", "g"), W("too", "g"), stk(alarms, PEACH, 5), W("per flow at BS1.", "w"),
       { k: "ico", id: "aster", h: 0.55, dy: 0.85 }, W("This is specific to", "g"), W("XGBoost.", "w")]
    : [W("Membuang", "g"), W("TTL", "w"), W("dan", "g"), W("hop", "w"), { k: "ico", id: "shield", h: 0.9 }, W("menangkap", "g"), W("SYN Flood", "w"), stk(det, PINK, -5),
       W("tetapi", "g"), W("alarm palsu", "w"), { k: "ico", id: "bell", h: 0.9 }, W("ikut naik", "g"), stk(alarms, PEACH, 5), W("per flow di BS1.", "w"),
       { k: "ico", id: "aster", h: 0.55, dy: 0.85 }, W("Efek ini khas", "g"), W("XGBoost.", "w")];
  const sentenceText = sentence.map((k) => (k.k === "w" ? k.s : k.k === "stk" ? k.items.map((i) => i.s).join(" ") : "")).filter(Boolean).join(" ");

  // scene 1: eight cards = the six ladder values + two extra findings (SYN Flood per flow, false alarms without TTL)
  const mainCards: PileCard[] = data.steps.map((s, i) => ({
    id: s.id, title: s.title[lang], value: fmtVal(s.after.value, s.unit, lang), tone: tone(i),
    icon: ({ reported: "BookOpen", leak: "EyeOff", labels: "Tags", clean: "BadgeCheck", site: "RadioTower", ttl: "Timer" } as Record<string, string>)[s.id] ?? "BookOpen",
    tag: s.id === "reported" ? tr("Reference", "Rujukan") : null,
  }));
  const extras: PileCard[] = [];
  if (sf) extras.push({ id: "site-flow", title: sf.label[lang], value: fmtVal(sf.value, "pct", lang), tone: tone(site.n), icon: "ShieldAlert", tag: null });
  if (hours[1]) extras.push({ id: "ttl-alarm", title: hours[1].label[lang], value: fmtVal(hours[1].value, "per_hour", lang), tone: tone(ttl.n), icon: "BellRing", tag: null });
  const all = [...mainCards, ...extras];
  const cards = Array.from({ length: FALLBACK_CARDS }, (_, i) => all[i % all.length]);

  // scene 6: verdict (I-D) and recommendations (I-E)
  const total = counts.ready + counts.validate + counts.not_ready;
  const sub = `${tr("of", "dari")} ${fmt(total, { lang })} ${tr("configurations", "konfigurasi")}`;
  const verdictHead: Seg[] = counts.ready === 0
    ? [{ s: tr("No configuration is", "Tidak ada konfigurasi yang"), g: true }, { s: tr("Ready without local validation.", "Siap tanpa validasi lokal.") }]
    : [{ s: `${fmt(counts.ready, { lang })} ${tr("of", "dari")} ${fmt(total, { lang })}`, g: true }, { s: tr("configurations are Ready.", "konfigurasi Siap.") }];
  const notes: Note[] = (["ready", "validate", "not_ready"] as const).map((k) => ({ status: k, count: fmt(counts[k], { lang }), sub, c: NOTE_C[k] }));

  return {
    headline: tr("Accuracy ", "Akurasi ") + fmtVal(rep.after.value, rep.unit, lang),
    subtitle: tr(
      "High lab accuracy is not permission to deploy at a new base station.",
      "Akurasi tinggi di laboratorium belum tentu aman dipasang di base station baru.",
    ),
    pct0, h2, layerA, layerB, sky, sentence, sentenceText,
    ttlCta: { ...ev(), href: evidenceHref(ttl.after.run_key) },
    cards, verdictHead, notes,
    recsHead: tr("Now what? Explore NIDD Gate", "Lalu apa? Jelajahi NIDD Gate"),
    recs: [
      tr("Split by session when you evaluate.", "Pisahkan sesi saat evaluasi."),
      tr("Validate across base stations in both directions.", "Uji lintas base station dalam dua arah."),
      tr("Track recall per attack and false alarms per hour.", "Pantau recall per serangan dan alarm palsu per jam."),
    ],
    recsCta: { label: tr("Start feature tour", "Mulai tur fitur"), href: "/readiness?tour=start" },
    recsSecondaryCta: { label: tr("Open dashboard", "Langsung ke dashboard"), href: "/readiness" },
  };
}
