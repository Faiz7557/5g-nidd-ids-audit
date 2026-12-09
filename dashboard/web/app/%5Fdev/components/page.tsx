"use client";
// Dev-only gallery of the core components (04 §5). The folder is %5Fdev so the URL is /_dev/components
// (a plain _dev folder is a private folder in the App Router and would not be routable).
// Every number here is EXAMPLE data to exercise the components, not a research result.
import { useState } from "react";
import { notFound } from "next/navigation";
import { t } from "@/lib/i18n";
import { AlarmItem } from "@/components/alarm-item";
import { AttackBar } from "@/components/attack-bar";
import { BarChart } from "@/components/charts/bar";
import { DotChart } from "@/components/charts/dot";
import { SlopeChart } from "@/components/charts/slope";
import { TimelineChart } from "@/components/charts/timeline";
import { ConfusionGrid } from "@/components/confusion-grid";
import { FindingCard } from "@/components/finding-card";
import { GateRow } from "@/components/gate-row";
import { LadderStep } from "@/components/ladder-step";
import { Pill } from "@/components/pill";
import { SegmentedControl } from "@/components/segmented-control";
import { ShowMath } from "@/components/show-math";
import { Skeleton } from "@/components/skeleton";
import { SourceTag, type SourceKind } from "@/components/source-tag";
import { StatTile } from "@/components/stat-tile";
import { StatusChip, STATUS_META, type Status } from "@/components/status-chip";
import { VerdictBanner } from "@/components/verdict-banner";
import { WordReveal } from "@/components/word-reveal";

const STATUSES = Object.keys(STATUS_META) as Status[];
const KINDS: SourceKind[] = ["estimate", "demo", "ai", "template", "heuristic", "reference"];

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-10">
      <h2 className="mb-3 text-lg font-semibold tracking-[-0.02em]">{title}</h2>
      <div className="flex flex-col gap-3">{children}</div>
    </section>
  );
}

function Demo() {
  const [seg, setSeg] = useState("b");
  const [open, setOpen] = useState(1);
  const [triage, setTriage] = useState("-");
  return (
    <>
      <WordReveal as="h1" text={t("Core components, example data only", "Komponen inti, hanya data contoh")} />
      <p className="mt-2 text-ink-3">
        <SourceTag kind="demo" /> {t("Every number on this page is an example, not a result.", "Semua angka di halaman ini hanya contoh, bukan hasil.")}
      </p>

      <Section title="StatusChip">
        <div className="flex flex-wrap gap-2">
          {STATUSES.map((s) => (
            <StatusChip key={s} status={s} />
          ))}
        </div>
        <StatusChip status="not_ready" size="lg" />
        <div className="flex flex-wrap gap-2">
          {KINDS.map((k) => (
            <SourceTag key={k} kind={k} />
          ))}
        </div>
      </Section>

      <Section title="VerdictBanner">
        <VerdictBanner verdict="validate" headline={t("Example headline: one strongest reason in one sentence.", "Contoh headline: satu alasan terkuat dalam satu kalimat.")} />
      </Section>

      <Section title="StatTile">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <StatTile label={t("Example caught", "Contoh tertangkap")} value="7,5 / 10" meaning={t("Example meaning line.", "Contoh baris arti.")} href="/evidence" />
          <StatTile label={t("Example alarms", "Contoh alarm")} value="3" meaning={t("Example meaning line.", "Contoh baris arti.")} tag="estimate" />
        </div>
      </Section>

      <Section title="GateRow">
        <div className="rounded-card border border-line px-4">
          <GateRow gate="G1" status="pass" why={t("Example reason in one short sentence.", "Contoh alasan dalam satu kalimat pendek.")} evidenceHref="/evidence" />
          <GateRow gate="G2" status="na" why={t("Cannot be assessed here.", "Tidak bisa dinilai di sini.")} evidenceHref="/evidence" />
        </div>
      </Section>

      <Section title="AttackBar">
        <div className="rounded-card border border-line px-4">
          <AttackBar cls="ExampleA" det={0.75} flowDet={0.3} missed={120} status="warn" />
          <AttackBar cls="ExampleB" det={0.2} missed={900} status="fail" />
          <AttackBar cls="ICMPFlood" det={1} missed={0} status="pass" />
        </div>
      </Section>

      <Section title="SegmentedControl">
        <SegmentedControl
          label={t("Example choice", "Contoh pilihan")}
          value={seg}
          onChange={setSeg}
          options={[
            { value: "a", label: "A" },
            { value: "b", label: "B" },
            { value: "c", label: "C", disabled: true, reason: t("Example reason", "Contoh alasan") },
          ]}
        />
      </Section>

      <Section title="ConfusionGrid">
        <ConfusionGrid
          labels={["Benign", "Attack1", "Attack2"]}
          cm={[
            [90, 6, 4],
            [10, 80, 10],
            [0, 50, 50],
          ]}
          highlightRow={2}
        />
      </Section>

      <Section title="AlarmItem">
        <ul className="m-0 list-none p-0">
          <AlarmItem row={{ id: 1, t: 3725, pred: "ExampleA", src: "10.0.0.1", dst: "10.0.0.2" }} onTriage={setTriage} />
        </ul>
        <p className="num text-ink-3">triage: {triage}</p>
      </Section>

      <Section title="FindingCard">
        <FindingCard
          finding={{
            id: "FX",
            title: { id: "Contoh temuan", en: "Example finding" },
            found: { id: "Contoh ditemukan.", en: "Example found." },
            breaks: { id: "Contoh yang rusak.", en: "Example what breaks." },
            did: { id: "Contoh yang kami lakukan.", en: "Example what we did." },
            metric: { label: { id: "Contoh angka kunci", en: "Example key number" }, value: 12.5, unit: "pct" },
            gate: null,
            run_key: null,
            source_path: "example.txt",
          }}
          logHref="/evidence"
        />
      </Section>

      <Section title="LadderStep">
        {[0, 1].map((i) => (
          <LadderStep
            key={i}
            index={i}
            title={t("Example step", "Contoh langkah") + ` ${i + 1}`}
            value="50%"
            delta="-10"
            note={t("Example note.", "Contoh catatan.")}
            tone={i === 0 ? 0 : 1}
            open={open === i}
            onToggle={() => setOpen(open === i ? -1 : i)}
            chart={<BarChart ariaLabel={t("Example bars", "Contoh bar")} categories={["A", "B"]} values={[50, 40]} unit="pct" height={120} />}
          />
        ))}
      </Section>

      <Section title="ShowMath / Pill / Skeleton">
        <ShowMath>
          <code>example = a / b</code>
        </ShowMath>
        <div className="flex gap-2">
          <Pill href="/">{t("Example link", "Contoh tautan")}</Pill>
          <Pill variant="ghost" onClick={() => {}}>
            {t("Example ghost", "Contoh ghost")}
          </Pill>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Skeleton shape="tile" />
          <Skeleton shape="row" />
          <Skeleton shape="text" />
        </div>
      </Section>

      <Section title="Charts">
        <p className="m-0 font-medium">{t("Example: bars with status colours", "Contoh: bar dengan warna status")}</p>
        <BarChart ariaLabel={t("Example bars", "Contoh bar")} categories={["A", "B", "C"]} values={[90, 55, 20]} tones={["pass", "warn", "fail"]} unit="pct" height={160} />
        <p className="m-0 font-medium">{t("Example: dots per seed and mean", "Contoh: titik per seed dan rata-rata")}</p>
        <DotChart
          ariaLabel={t("Example dots", "Contoh titik")}
          categories={["M1", "M2"]}
          seeds={[
            { name: "s0", values: [60, 55] },
            { name: "s1", values: [70, 58] },
            { name: "s2", values: [65, 62] },
          ]}
          mean={[65, 58]}
          unit="pct"
          height={160}
        />
        <p className="m-0 font-medium">{t("Example: slope between two settings", "Contoh: slope antar dua kondisi")}</p>
        <SlopeChart ariaLabel={t("Example slope", "Contoh slope")} labels={["X", "Y"]} series={[{ name: "M1", values: [95, 40] }, { name: "M2", values: [90, 70] }]} unit="pct" />
        <p className="m-0 font-medium">{t("Example: counts over time", "Contoh: hitungan dari waktu ke waktu")}</p>
        <TimelineChart
          ariaLabel={t("Example timeline", "Contoh timeline")}
          labels={["1", "2", "3", "4"]}
          series={[
            { name: t("caught", "tertangkap"), values: [3, 5, 2, 4], tone: "pass" },
            { name: t("false alarm", "alarm palsu"), values: [1, 0, 2, 1], tone: "fail" },
          ]}
          height={180}
        />
      </Section>
    </>
  );
}

export default function DevComponents() {
  if (process.env.NODE_ENV === "production") notFound();
  return <Demo />;
}
