import type { Mood } from "../domain/mascot";

export type Eyes =
  | "open"
  | "wide"
  | "up"
  | "down"
  | "side"
  | "closed"
  | "happy"
  | "flat"
  | "squeezed";
export type Mouth =
  "smile" | "grin" | "small" | "o" | "flat" | "worried" | "chew" | "wavy";
export type Arms = "down" | "wave" | "up" | "cheek" | "hold" | "belly";
export type ExtraKind =
  | "zzz"
  | "dots"
  | "glass"
  | "sparkle"
  | "pause"
  | "rumble"
  | "drool"
  | "flame"
  | "ice"
  | "question"
  | "steam"
  | "kiss";
export type Face = { eyes: Eyes; mouth: Mouth; arms: Arms; extra?: ExtraKind };

// A new state is a new line here.
export const faces: Record<Mood, Face> = {
  idle: { eyes: "open", mouth: "smile", arms: "wave" },
  thinking: { eyes: "up", mouth: "small", arms: "cheek", extra: "dots" },
  searching: { eyes: "side", mouth: "small", arms: "down", extra: "glass" },
  attentive: { eyes: "open", mouth: "small", arms: "down" },
  concerned: { eyes: "open", mouth: "worried", arms: "down" },
  offline: { eyes: "flat", mouth: "flat", arms: "down", extra: "pause" },
  sleep: { eyes: "closed", mouth: "small", arms: "down", extra: "zzz" },
  success: { eyes: "happy", mouth: "grin", arms: "up", extra: "sparkle" },
  nod: { eyes: "closed", mouth: "small", arms: "down" },
  // Food emotions.
  hungry: { eyes: "wide", mouth: "o", arms: "belly", extra: "rumble" },
  drooling: { eyes: "wide", mouth: "smile", arms: "down", extra: "drool" },
  munching: { eyes: "happy", mouth: "chew", arms: "hold" },
  fireMouth: { eyes: "squeezed", mouth: "o", arms: "up", extra: "flame" },
  brainFreeze: { eyes: "squeezed", mouth: "wavy", arms: "cheek", extra: "ice" },
  foodComa: { eyes: "closed", mouth: "small", arms: "belly", extra: "zzz" },
  proudChef: { eyes: "happy", mouth: "small", arms: "cheek", extra: "kiss" },
  curious: { eyes: "side", mouth: "o", arms: "down", extra: "question" },
  waiting: { eyes: "up", mouth: "smile", arms: "belly", extra: "steam" },
  feast: { eyes: "happy", mouth: "grin", arms: "up", extra: "sparkle" },
  cheeky: { eyes: "happy", mouth: "grin", arms: "up" },
  watching: { eyes: "down", mouth: "small", arms: "down" },
  lookout: { eyes: "side", mouth: "smile", arms: "wave" },
};
