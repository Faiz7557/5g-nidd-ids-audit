import { expect, test } from "vitest";
import { fmt } from "@/lib/format";

test("fmt id/en", () => {
  expect(fmt(0.9023, { digits: 4, lang: "id" })).toBe("0,9023");
  expect(fmt(0.9023, { digits: 4, lang: "en" })).toBe("0.9023");
  expect(fmt(281529, { lang: "id" })).toBe("281.529");
  expect(fmt(281529, { lang: "en" })).toBe("281,529");
  expect(fmt(0.9812, { pct: true, digits: 2, lang: "id" })).toBe("98,12%");
  expect(fmt(null)).toBe("–");
});
