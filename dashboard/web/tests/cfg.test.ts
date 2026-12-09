import { expect, test } from "vitest";
import { cfg } from "@/lib/cfg";

test("cfg defaults on garbage", () => {
  expect(cfg.parse(new URLSearchParams("model=svm&budget=-5"))).toEqual({
    model: "xgb",
    feat: "F2",
    data: "B",
    train_bs: 2,
    target: "9c",
    budget: 10,
  });
  expect(cfg.key({ model: "dt", feat: "F2", data: "B", train_bs: 1, target: "9c" })).toBe("B|F2|P3a|dt|9c");
});

test("cfg query round trip", () => {
  const c = cfg.parse(new URLSearchParams("model=dt&feat=F3&data=A&train=1&target=bin&budget=25"));
  expect(cfg.parse(new URLSearchParams(cfg.toQuery(c)))).toEqual(c);
});
