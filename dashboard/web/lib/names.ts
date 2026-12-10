/** Display names of readiness gates (G1-G5) and data-check ids (U1-U8, 05 §4.6), as [en, id]. */
export const GATE_NAME: Record<string, [string, string]> = {
  G1: ["Position leak", "Bocoran posisi"],
  G2: ["Label integrity", "Integritas label"],
  G3: ["Evaluation unit", "Unit evaluasi"],
  G4: ["Site move", "Pindah BS"],
  G5: ["TTL shortcut", "Jalan pintas TTL"],
  U1: ["Column structure", "Struktur kolom"],
  U2: ["Position marker columns", "Kolom penanda posisi"],
  U3: ["Labels", "Label"],
  U4: ["Conflicting patterns", "Pola bertentangan"],
  U5: ["Duplicate patterns", "Duplikat pola"],
  U6: ["Rows vs flows", "Baris vs flow"],
  U7: ["TTL shortcut", "Jalan pintas TTL"],
  U8: ["Targets without normal traffic", "Tujuan tanpa trafik normal"],
};

/** "G1 Position leak" in the given language; the bare id if unknown. */
export const gateLabel = (id: string, lang: "en" | "id") => {
  const n = GATE_NAME[id]?.[lang === "en" ? 0 : 1];
  return n ? `${id} ${n}` : id;
};
