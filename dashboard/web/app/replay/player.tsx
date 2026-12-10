"use client";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { Pause, Play, RotateCcw } from "lucide-react";
import { AlarmItem, type TriageVerdict } from "@/components/alarm-item";
import { AskContext } from "@/components/ask-panel";
import { TimelineChart } from "@/components/charts/timeline";
import { SegmentedControl } from "@/components/segmented-control";
import { SidebarControls } from "@/components/sidebar-context";
import { SourceTag } from "@/components/source-tag";
import { StatTile } from "@/components/stat-tile";
import { WordReveal } from "@/components/word-reveal";
import { api } from "@/lib/api";
import { fmt } from "@/lib/format";
import { t, useLang } from "@/lib/i18n";

export const DEFAULT_MODEL = "xgb-F2-bs2";
export const isModelId = (s: string) => /^(dt|xgb)-F[23]-bs[12]$/.test(s);

interface Row {
  id: number;
  t: number;
  cls: string;
  pred: string;
  src: string;
  dst: string;
  alarm: boolean;
}
interface Stream {
  test_bs: number;
  total: number;
  duration_s: number;
  next_cursor: number | null;
  rows: Row[];
}
interface Summary {
  per_class: { cls: string; n: number; caught: number; missed: number }[];
  alarms: number;
  false_alarms: number;
  duration_s: number;
}
interface TriageSum {
  true_alarm: number;
  false_alarm: number;
  unsure: number;
}
interface Snap {
  clock: number;
  testBs: number | null;
  duration: number;
  alarms: number;
  falseAlarms: number;
  missed: number;
  feed: Row[];
  quiet: number[];
  miss: number[];
  alarm: number[];
  done: boolean;
}

const EMPTY: Snap = { clock: 0, testBs: null, duration: 0, alarms: 0, falseAlarms: 0, missed: 0, feed: [], quiet: [], miss: [], alarm: [], done: false };
const PAGE = 500;
const FEED_MAX = 30;
const SPEEDS = [1, 10, 30, 60];

/** Plays the sample at `speed` x real time. Two pages are kept buffered ahead; stops at the end of the sample. */
export function useReplay(modelId: string, speed: number) {
  const [snap, setSnap] = useState<Snap>(EMPTY);
  const [playing, setPlaying] = useState(true);
  const [run, setRun] = useState(0);
  const [error, setError] = useState(false);
  const live = useRef({ speed, playing });
  useEffect(() => {
    live.current = { speed, playing };
  }, [speed, playing]);

  useEffect(() => {
    let dead = false;
    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const buf: Row[] = [];
    let cursor: number | null = 0;
    let fetching = false;
    let idx = 0;
    let clock = 0;
    let last = performance.now();
    const s: Snap = { ...EMPTY, feed: [], quiet: [], miss: [], alarm: [] };
    setSnap(EMPTY); // eslint-disable-line react-hooks/set-state-in-effect
    setPlaying(true);
    setError(false);

    const load = async () => {
      if (fetching || cursor === null) return;
      fetching = true;
      try {
        const r = await api<Stream>(`/replay/stream?model_id=${encodeURIComponent(modelId)}&cursor=${cursor}&limit=${PAGE}`);
        if (dead) return;
        if (s.testBs === null) {
          const nb = Math.floor(r.duration_s / 60) + 1;
          Object.assign(s, { testBs: r.test_bs, duration: r.duration_s, quiet: Array(nb).fill(0), miss: Array(nb).fill(0), alarm: Array(nb).fill(0) });
        }
        buf.push(...r.rows);
        cursor = r.next_cursor;
      } catch {
        if (!dead) setError(true);
        cursor = null;
      } finally {
        fetching = false;
      }
    };
    const ahead = () => {
      if (buf.length - idx < 2 * PAGE) void load();
    };
    void load().then(ahead);

    const tick = () => {
      const now = performance.now();
      const dt = (now - last) / 1000;
      last = now;
      if (s.testBs === null || s.done || !live.current.playing) return;
      let target = clock + dt * live.current.speed;
      if (idx >= buf.length && cursor !== null) target = clock; // wait for the next page
      while (idx < buf.length && buf[idx].t <= target) {
        const r = buf[idx++];
        const m = Math.min(Math.floor(r.t / 60), s.quiet.length - 1);
        if (r.alarm) {
          s.alarms++;
          s.alarm[m]++;
          if (r.cls === "Benign") s.falseAlarms++;
          s.feed.unshift(r);
          if (s.feed.length > FEED_MAX) s.feed.pop();
        } else if (r.cls === "Benign") s.quiet[m]++;
        else {
          s.missed++;
          s.miss[m]++;
        }
      }
      clock = target;
      if (idx >= buf.length && cursor === null) {
        s.done = true;
        clock = Math.max(clock, s.duration);
        setPlaying(false);
      }
      ahead();
      setSnap({ ...s, clock, feed: [...s.feed], quiet: [...s.quiet], miss: [...s.miss], alarm: [...s.alarm] });
    };
    const timer = setInterval(tick, reduced ? 1000 : 500);
    return () => {
      dead = true;
      clearInterval(timer);
    };
  }, [modelId, run]);

  const restart = useCallback(() => setRun((n) => n + 1), []);
  return { snap, playing, setPlaying, restart, error };
}

const clock = (s: number) => [s / 3600, (s / 60) % 60, s % 60].map((v) => String(Math.floor(v)).padStart(2, "0")).join(":");
const card = "rounded-card border border-line bg-panel p-4 shadow-(--shadow-card) md:p-5";
const h2 = "m-0 mb-3 text-lg font-semibold";
const perHour = (s: Summary) => (s.duration_s > 0 ? s.false_alarms / (s.duration_s / 3600) : 0);
const synMissed = (s: Summary) => s.per_class.find((c) => c.cls === "SYNFlood")?.missed ?? 0;

function useRole() {
  const [role, setRole] = useState("manager");
  useEffect(() => {
    const m = document.cookie.match(/(?:^|; )role=(\w+)/);
    if (m) setRole(m[1]); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);
  return role;
}

export function Player({ initial }: { initial?: string }) {
  const { lang } = useLang();
  const role = useRole();
  const canTriage = role === "operator" || role === "analyst";
  const start = initial && isModelId(initial) ? initial : DEFAULT_MODEL;
  const [model, setModel] = useState(start.split("-")[0]);
  const [feat, setFeat] = useState(start.split("-")[1]);
  const [train, setTrain] = useState(start.slice(-1));
  const [speed, setSpeed] = useState(10);
  const [truth, setTruth] = useState(false);
  const [compare, setCompare] = useState(false);
  const [done, setDone] = useState<Set<number>>(new Set());
  const [tri, setTri] = useState<TriageSum | null>(null);
  const [cmp, setCmp] = useState<{ with: Summary; without: Summary } | null>(null);

  const id = `${model}-${feat}-bs${train}`;
  const { snap, playing, setPlaying, restart, error } = useReplay(id, speed);
  const n = (v: number) => fmt(v, { digits: 0, lang });

  const loadTri = useCallback(() => {
    api<TriageSum>(`/triage/summary?model_id=${id}`).then(setTri, () => setTri(null));
  }, [id]);
  useEffect(() => {
    loadTri();
    setDone(new Set()); // eslint-disable-line react-hooks/set-state-in-effect
  }, [loadTri]);

  useEffect(() => {
    if (!compare) return;
    let dead = false;
    const get = (f: string) => api<Summary>(`/replay/summary?model_id=${model}-${f}-bs${train}`);
    Promise.all([get("F2"), get("F3")]).then(
      ([a, b]) => !dead && setCmp({ with: a, without: b }),
      () => !dead && setCmp(null),
    );
    return () => {
      dead = true;
    };
  }, [compare, model, train]);

  const triage = (row: Row, verdict: TriageVerdict) =>
    api("/triage", { method: "POST", body: JSON.stringify({ model_id: id, row_id: row.id, verdict }) }).then(() => {
      setDone((d) => new Set(d).add(row.id));
      loadTri();
    });

  const hours = snap.clock / 3600;
  const rate = hours > 0 ? snap.falseAlarms / hours : 0;
  const rateAll = hours > 0 ? snap.alarms / hours : 0;
  const pending = snap.feed.filter((r) => !done.has(r.id)).length;
  const bsName = snap.testBs ? `BS${snap.testBs}` : "BS?";
  const labels = snap.quiet.map((_, i) => String(i));
  const dtNote = model === "dt";

  return (
    <div className="flex flex-col gap-6">
      <AskContext value={{ page: "replay", model_id: id }} />
      <SidebarControls
        title={t("Replay controls", "Kontrol replay")}
        summary={`${model.toUpperCase()} · ${feat} · BS${train}→BS${train === "1" ? "2" : "1"} · ${speed}×`}
      >
        <div data-tour="replay-controls" aria-label={t("Controls", "Kontrol")} className="flex flex-col gap-3">
          <div className="grid grid-cols-2 gap-1.5">
            <button
              type="button"
              disabled={snap.done}
              onClick={() => setPlaying(!playing)}
              className="inline-flex min-h-[44px] cursor-pointer items-center justify-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-2.5 text-[12px] font-semibold text-ink transition-colors hover:bg-rail disabled:cursor-not-allowed disabled:opacity-50 lg:min-h-8"
            >
              {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              {playing ? t("Pause", "Jeda") : t("Play", "Putar")}
            </button>
            <button
              type="button"
              onClick={restart}
              className="inline-flex min-h-[44px] cursor-pointer items-center justify-center gap-1.5 rounded-ctl border border-line-2 bg-panel px-2.5 text-[12px] font-semibold text-ink transition-colors hover:bg-rail lg:min-h-8"
            >
              <RotateCcw size={14} aria-hidden="true" />
              {t("Restart", "Ulang")}
            </button>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Speed", "Kecepatan")}</span>
            <SegmentedControl
              label={t("Speed", "Kecepatan")}
              variant="grid"
              columns={4}
              value={String(speed)}
              onChange={(v) => setSpeed(Number(v))}
              options={SPEEDS.map((s) => ({ value: String(s), label: `${s}×` }))}
            />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Live model", "Model live")}</span>
            <SegmentedControl
              label={t("Live model", "Model live")}
              variant="grid"
              columns={2}
              value={model}
              onChange={setModel}
              options={[
                { value: "xgb", label: "XGBoost" },
                { value: "dt", label: t("Decision Tree", "Decision Tree") },
              ]}
            />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Features", "Fitur")}</span>
            <SegmentedControl
              label={t("Features", "Fitur")}
              variant="grid"
              columns={2}
              value={feat}
              onChange={setFeat}
              options={[
                { value: "F2", label: t("46 features", "46 fitur") },
                { value: "F3", label: t("Without TTL/hop", "Tanpa TTL/hop") },
              ]}
            />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[11.5px] font-medium text-ink-3">{t("Direction", "Arah")}</span>
            <SegmentedControl
              label={t("Direction", "Arah")}
              variant="grid"
              columns={2}
              value={train}
              onChange={setTrain}
              options={[
                { value: "1", label: "BS1→BS2" },
                { value: "2", label: "BS2→BS1" },
              ]}
            />
          </div>
          <p className="m-0 text-[11.5px] leading-snug text-ink-3">
            {t(
              // source: dashboard/pipeline/replay.py REPLAY_PER_BS = 25000
              "The demo model is retrained with seed 0 on data B. The replay uses a sample of about 25,000 flows per BS. Numbers can differ slightly from Evidence.",
              "Model demo dilatih ulang dengan seed 0 pada data B. Replay memakai sampel ±25.000 flow per BS. Angka bisa berbeda sedikit dari Bukti.",
            )}
          </p>
        </div>
      </SidebarControls>

      <WordReveal as="h1" text={t("Replay: a shift in the NOC", "Replay: satu shift di NOC")} />
      {error && (
        <p role="alert" className="m-0 text-sm text-fail-ink">
          {t("The replay could not be loaded.", "Replay tidak bisa dimuat.")}
        </p>
      )}

      <p data-testid="headline" className="m-0 text-lg font-semibold">
        {t(
          `Hour ${Math.floor(hours) + 1} at ${bsName}: ${n(snap.alarms)} alarms, ${n(snap.falseAlarms)} of them false. ${n(snap.missed)} attacks missed.`,
          `Jam ke-${Math.floor(hours) + 1} di ${bsName}: ${n(snap.alarms)} alarm, ${n(snap.falseAlarms)} di antaranya palsu. ${n(snap.missed)} serangan lolos.`,
        )}
      </p>

      <section data-tour="replay-counters" aria-label={t("Counters", "Penghitung")} className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <StatTile
          label={t("Dataset clock", "Jam dataset")}
          value={clock(snap.clock)}
          meaning={snap.done ? t("End of the sample", "Akhir sampel") : t(`${speed}× real time`, `${speed}× waktu nyata`)}
        />
        <StatTile
          label={t("Alarms per hour", "Alarm per jam")}
          value={n(rateAll)}
          meaning={t(`${n(rate)} false alarms per hour`, `${n(rate)} alarm palsu per jam`)}
          tag="demo"
        />
        <StatTile label={t("Attacks missed", "Serangan lolos")} value={n(snap.missed)} meaning={t("Attack flows without an alarm", "Flow serangan tanpa alarm")} tag="demo" />
        <StatTile
          label={t("Alarms awaiting triage", "Alarm menunggu triase")}
          value={n(canTriage ? pending : snap.feed.length)}
          meaning={canTriage ? t("Among the latest alarms", "Di antara alarm terbaru") : t("Triage is for operators and analysts", "Triase untuk operator dan analis")}
        />
      </section>

      <section data-tour="replay-timeline" className={card}>
        <h2 className={h2}>{t("Timeline per minute", "Garis waktu per menit")}</h2>
        <TimelineChart
          ariaLabel={t("Flows per minute: normal, missed attacks, alarms", "Flow per menit: normal, serangan lolos, alarm")}
          labels={labels}
          series={[
            { name: t("Normal, no alarm", "Normal, tanpa alarm"), values: snap.quiet, tone: "na" },
            { name: t("Attack missed", "Serangan lolos"), values: snap.miss, tone: "fail" },
            { name: t("Alarm", "Alarm"), values: snap.alarm, tone: "warn" },
          ]}
          height={220}
        />
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section data-tour="replay-feed" data-testid="feed" className={card}>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="m-0 text-lg font-semibold">{t("Alarm feed", "Feed alarm")}</h2>
            <label className="flex cursor-pointer items-center gap-2 text-[12.5px] text-ink-2">
              <input type="checkbox" checked={truth} onChange={(e) => setTruth(e.target.checked)} />
              {t("Answer key", "Kunci jawaban")}
            </label>
          </div>
          {snap.feed.length === 0 ? (
            <p className="m-0 text-sm text-ink-3">{t("No alarms yet.", "Belum ada alarm.")}</p>
          ) : (
            <ul className="m-0 max-h-[520px] list-none overflow-y-auto p-0">
              {snap.feed.map((r) => (
                <Fragment key={r.id}>
                  <AlarmItem
                    row={{ id: r.id, t: r.t, pred: r.pred, src: r.src, dst: r.dst }}
                    onTriage={canTriage && !done.has(r.id) ? (v) => void triage(r, v) : undefined}
                  />
                  {truth && (
                    <li className="list-none border-b border-line pb-1.5 text-[12.5px] text-ink-3">
                      {t("Actual type", "Jenis sebenarnya")}: {r.cls === "Benign" ? t("Benign (false alarm)", "Benign (alarm palsu)") : r.cls}
                    </li>
                  )}
                </Fragment>
              ))}
            </ul>
          )}
        </section>

        <div className="flex flex-col gap-6">
          <section data-tour="replay-missed" data-testid="missed" className={card}>
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="m-0 text-lg font-semibold">{t("Attacks missed", "Serangan lolos")}</h2>
              <label data-tour="ttl-toggle" className="flex cursor-pointer items-center gap-2 text-[12.5px] text-ink-2">
                <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
                {t("Compare with and without TTL/hop", "Bandingkan dengan dan tanpa TTL/hop")}
              </label>
            </div>
            {compare && cmp ? (
              <div data-testid="ttl-compare" className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {(
                  [
                    ["ttl-with", t("With TTL/hop (46 features)", "Dengan TTL/hop (46 fitur)"), cmp.with],
                    ["ttl-without", t("Without TTL/hop", "Tanpa TTL/hop"), cmp.without],
                  ] as const
                ).map(([tid, title, s]) => (
                  <div key={tid} data-testid={tid} className="flex flex-col gap-1 rounded-ctl border border-line p-3">
                    <span className="text-[12.5px] font-medium text-ink-3">{title}</span>
                    <span className="text-sm">
                      {t("SYN Flood missed", "SYN Flood lolos")}: <b data-testid="syn-missed" className="num">{n(synMissed(s))}</b>
                    </span>
                    <span className="text-sm">
                      {t("False alarms per hour", "Alarm palsu per jam")}: <b data-testid="fa-hour" className="num">{n(perHour(s))}</b>
                    </span>
                  </div>
                ))}
                <p className="m-0 text-[12.5px] text-ink-2 sm:col-span-2">
                  {t(
                    "Dropping TTL/hop changes the missed SYN Flood flows and the false alarms per hour together, so read both numbers.",
                    "Membuang TTL/hop mengubah SYN Flood yang lolos dan alarm palsu per jam sekaligus, jadi baca kedua angkanya.",
                  )}
                </p>
                {dtNote && (
                  <p className="m-0 text-[12.5px] text-ink-3 sm:col-span-2">
                    {t("The TTL effect is specific to XGBoost. Dropping TTL/hop catches more SYN Floods, but false alarms rise.", "Efek TTL ini khas XGBoost. Membuang TTL/hop menangkap lebih banyak SYN Flood, tetapi alarm palsu bertambah.")}
                  </p>
                )}
              </div>
            ) : (
              <MissedList id={id} />
            )}
          </section>

          <section data-tour="replay-triage" data-testid="triage-summary" className={card}>
            <div className="mb-3 flex items-center justify-between gap-2">
              <h2 className="m-0 text-lg font-semibold">{t("Triage summary", "Ringkasan triase")}</h2>
              <SourceTag kind="demo" />
            </div>
            <dl className="m-0 grid grid-cols-3 gap-3 text-sm">
              {(
                [
                  ["triage-true", t("Real attack", "Serangan nyata"), tri?.true_alarm],
                  ["triage-false", t("False alarm", "Alarm palsu"), tri?.false_alarm],
                  ["triage-unsure", t("Not sure", "Ragu"), tri?.unsure],
                ] as const
              ).map(([tid, label, v]) => (
                <div key={tid}>
                  <dt className="text-[12.5px] text-ink-3">{label}</dt>
                  <dd data-testid={tid} className="num m-0 text-2xl font-semibold">
                    {v === undefined ? "–" : n(v)}
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        </div>
      </div>
    </div>
  );
}

/** P-F without the TTL toggle: the missed attacks per class for the current model. */
function MissedList({ id }: { id: string }) {
  const { lang } = useLang();
  const [s, setS] = useState<Summary | null>(null);
  useEffect(() => {
    let dead = false;
    api<Summary>(`/replay/summary?model_id=${id}`).then(
      (r) => !dead && setS(r),
      () => !dead && setS(null),
    );
    return () => {
      dead = true;
    };
  }, [id]);
  if (!s) return <p className="m-0 text-sm text-ink-3">{t("Loading.", "Memuat.")}</p>;
  const rows = s.per_class.filter((c) => c.missed > 0).sort((a, b) => b.missed - a.missed);
  return (
    <ul className="m-0 flex list-none flex-col gap-1.5 p-0 text-sm">
      {rows.map((c) => (
        <li key={c.cls} className="flex justify-between gap-3 border-b border-line py-1">
          <span>{c.cls}</span>
          <span className="num text-ink-2">
            {fmt(c.missed, { digits: 0, lang })} / {fmt(c.n, { digits: 0, lang })}
          </span>
        </li>
      ))}
      <li className="pt-1 text-[12.5px] text-ink-3">
        {t(`${fmt(perHour(s), { digits: 0, lang })} false alarms per hour over the whole sample`, `${fmt(perHour(s), { digits: 0, lang })} alarm palsu per jam pada seluruh sampel`)}
      </li>
    </ul>
  );
}
