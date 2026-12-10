import { expect, test } from "vitest";
import { EXAMPLE_COUNTS, EXAMPLE_ILLUSION } from "@/components/story/fixture";
import { buildStory, chartSpec, evidenceHref, fmtVal, stepOf, stepSummary, STEP_IDS } from "@/components/story/story-data";

// Fixture numbers are made up; these tests check the mapping, not research results.
const ttl = stepOf(EXAMPLE_ILLUSION, "ttl");

test("steps keep the six anchors in order", () => {
  expect(EXAMPLE_ILLUSION.steps.map((s) => s.id)).toEqual([...STEP_IDS]);
});

test("fmtVal follows language and unit", () => {
  expect(fmtVal(0.9, "acc", "id")).toBe("90,00%");
  expect(fmtVal(0.9, "acc", "en")).toBe("90.00%");
  expect(fmtVal(0.99, "f1", "id")).toBe("0,9900");
  expect(fmtVal(1.5, "per_hour", "id")).toBe("1,5/jam");
  expect(fmtVal(1.5, "per_hour", "en")).toBe("1.5/h");
});

test("evidence href encodes run keys and skips the reference card", () => {
  expect(evidenceHref("EX|run|0")).toBe("/evidence/EX%7Crun%7C0");
  expect(evidenceHref(null)).toBeNull();
  expect(buildStory(EXAMPLE_ILLUSION, EXAMPLE_COUNTS, "id").layerA.parts.some((p) => p.href?.startsWith("/evidence/"))).toBe(true);
});

test("TTL summary shows both sides: detection and false alarms", () => {
  const id = stepSummary(ttl, "id");
  expect(id.delta).toContain("40,00% → 95,00%");
  expect(id.delta).toContain("alarm palsu");
  expect(id.delta).toContain("1,0/jam → 10,0/jam");
  const m = buildStory(EXAMPLE_ILLUSION, EXAMPLE_COUNTS, "en");
  expect(m.sentenceText).toContain("40.00% → 95.00%");
  expect(m.sentenceText).toContain("1.0/h → 10.0/h");
  expect(m.sentenceText).toMatch(/false alarms/);
});

test("eight pile cards, reference card is tagged, subtitle and dual CTAs target readiness", () => {
  const m = buildStory(EXAMPLE_ILLUSION, EXAMPLE_COUNTS, "id");
  expect(m.cards).toHaveLength(8);
  expect(m.cards[0]).toMatchObject({ id: "reported", tag: "Rujukan" });
  expect(m.cards.map((c) => c.id).slice(0, 6)).toEqual([...STEP_IDS]);
  expect(m.headline).toBe("Akurasi 95,00%");
  expect(m.subtitle.length).toBeGreaterThan(10);
  expect(m.recsCta.href).toBe("/readiness?tour=start");
  expect(m.recsSecondaryCta.href).toBe("/readiness");
  expect(stepOf(EXAMPLE_ILLUSION, "reported").after.run_key).toBeNull();
});

test("verdict notes come from the counts, and the 'none ready' sentence needs ready = 0", () => {
  const m = buildStory(EXAMPLE_ILLUSION, EXAMPLE_COUNTS, "id");
  expect(m.notes.map((n) => [n.status, n.count])).toEqual([["ready", "0"], ["validate", "6"], ["not_ready", "10"]]);
  expect(m.verdictHead.map((s) => s.s).join(" ")).toContain("Siap tanpa validasi lokal");
  const other = buildStory(EXAMPLE_ILLUSION, { ready: 2, validate: 3, not_ready: 1 }, "en");
  expect(other.verdictHead.map((s) => s.s).join(" ")).toContain("2 of 6");
});

test("chart specs map each step", () => {
  const s = (id: Parameters<typeof stepOf>[1]) => chartSpec(stepOf(EXAMPLE_ILLUSION, id), "id");
  expect(s("reported")).toBeNull();
  expect(s("leak")).toMatchObject({ kind: "bar", values: [80, 85, 90] });
  const lab = s("labels");
  expect(lab).toMatchObject({ kind: "bar", values: [80, 75] });
  const site = s("site");
  expect(site?.kind).toBe("seeds");
  if (site?.kind === "seeds") {
    expect(site.slope.series.map((x) => x.name)).toEqual(["DT", "XGBoost"]); // RF has no lab point
    expect(site.dot.categories).toHaveLength(5);
    expect(site.dot.seeds).toHaveLength(3);
  }
  const pair = s("ttl");
  expect(pair).toMatchObject({ kind: "pair", values: [40, 95] });
  if (pair?.kind === "pair") expect(pair.alarms.map((a) => a.value)).toEqual(["1,0/jam", "10,0/jam"]);
});

test("copy has no em dash and no per-session wording, in both languages", () => {
  for (const lang of ["id", "en"] as const) {
    const all = JSON.stringify(buildStory(EXAMPLE_ILLUSION, EXAMPLE_COUNTS, lang)) + JSON.stringify(EXAMPLE_ILLUSION.steps.map((x) => chartSpec(x, lang)));
    expect(all).not.toContain("—");
    expect(all).not.toMatch(/per sesi|per session|label diperbaiki|labels fixed/i);
  }
});
