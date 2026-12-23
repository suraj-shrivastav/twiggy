import type { Mood } from "../domain/mascot";

export type Eyes =
  "open" | "wide" | "up" | "side" | "closed" | "happy" | "flat" | "squeezed";
export type Mouth =
  "smile" | "grin" | "small" | "o" | "flat" | "worried" | "chew";
export type Arms = "down" | "wave" | "up" | "cheek" | "hold" | "belly";
export type ExtraKind = "zzz" | "dots" | "glass" | "sparkle" | "pause";
export type Face = { eyes: Eyes; mouth: Mouth; arms: Arms; extra?: ExtraKind };

// A new state is a new line here. A mood without a line shows the idle face.
export const faces: Partial<Record<Mood, Face>> & { idle: Face } = {
  idle: { eyes: "open", mouth: "smile", arms: "wave" },
  thinking: { eyes: "up", mouth: "small", arms: "cheek", extra: "dots" },
  searching: { eyes: "side", mouth: "small", arms: "down", extra: "glass" },
  attentive: { eyes: "open", mouth: "small", arms: "down" },
  concerned: { eyes: "open", mouth: "worried", arms: "down" },
  offline: { eyes: "flat", mouth: "flat", arms: "down", extra: "pause" },
  sleep: { eyes: "closed", mouth: "small", arms: "down", extra: "zzz" },
  success: { eyes: "happy", mouth: "grin", arms: "up", extra: "sparkle" },
  nod: { eyes: "closed", mouth: "small", arms: "down" },
};
