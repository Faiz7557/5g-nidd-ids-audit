export interface Cfg {
  model: "dt" | "rf" | "xgb";
  feat: "F1" | "F2" | "F3" | "Fsrc" | "Fdst";
  data: "A" | "B";
  train_bs: 1 | 2;
  target: "9c" | "bin";
}

const MODELS = ["dt", "rf", "xgb"] as const;
const FEATS = ["F1", "F2", "F3", "Fsrc", "Fdst"] as const;
const DATAS = ["A", "B"] as const;
const TARGETS = ["9c", "bin"] as const;

// Defaults of 03 §2.1: the paper's figure configuration (verdict not_ready).
export const DEFAULT_CFG: Cfg & { budget: number } = {
  model: "xgb",
  feat: "F2",
  data: "B",
  train_bs: 2,
  target: "9c",
  budget: 10,
};

function pick<T extends string>(v: string | null, allowed: readonly T[], d: T): T {
  return allowed.includes(v as T) ? (v as T) : d;
}

function parse(search: URLSearchParams): Cfg & { budget: number } {
  const b = Number(search.get("budget"));
  const t = search.get("train");
  return {
    model: pick(search.get("model"), MODELS, DEFAULT_CFG.model),
    feat: pick(search.get("feat"), FEATS, DEFAULT_CFG.feat),
    data: pick(search.get("data"), DATAS, DEFAULT_CFG.data),
    train_bs: t === "1" ? 1 : t === "2" ? 2 : DEFAULT_CFG.train_bs,
    target: pick(search.get("target"), TARGETS, DEFAULT_CFG.target),
    budget: search.get("budget") !== null && b >= 1 && b <= 100 ? b : DEFAULT_CFG.budget,
  };
}

function toQuery(c: Cfg & { budget?: number }): string {
  const p = new URLSearchParams({
    model: c.model,
    feat: c.feat,
    data: c.data,
    train: String(c.train_bs),
    target: c.target,
  });
  if (c.budget !== undefined) p.set("budget", String(c.budget));
  return p.toString();
}

/** cross_key as in 05 §6: "{data}|{feat}|{P3a|P3b}|{model}|{target}". */
function key(c: Cfg): string {
  return [c.data, c.feat, c.train_bs === 1 ? "P3a" : "P3b", c.model, c.target].join("|");
}

export const cfg = { parse, toQuery, key };
