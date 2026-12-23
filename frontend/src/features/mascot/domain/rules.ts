import { courseOf, isCold, propFor } from "./food";
import type {
  MascotEvent,
  Moment,
  Mood,
  Plate,
  Presence,
  Situation,
} from "./mascot";

// What Miso has already reacted to and tasted this session.
export type Memory = {
  told: ReadonlySet<string>;
  cuisines: ReadonlySet<string>;
};
export const blank: Memory = { told: new Set(), cuisines: new Set() };

// How long a reaction stays before Miso goes back to the situation.
export const MOMENT_MS = 4500;
// Without anything happening for this long, Miso naps.
export const NAP_MS = 120000;
const SPICY = 4;
const FEAST_SIZE = 5;

type Of<K extends MascotEvent["kind"]> = Extract<MascotEvent, { kind: K }>;
type Rule<K extends MascotEvent["kind"] = MascotEvent["kind"]> = {
  on: K;
  mood: Mood;
  line?: string;
  // The reaction's identity, or nothing when the rule does not apply.
  key: (event: Of<K>, memory: Memory) => string | undefined;
};
const rule = <K extends MascotEvent["kind"]>(r: Rule<K>) =>
  r as unknown as Rule;

const portions = (plate: Plate) =>
  plate.reduce((sum, item) => sum + item.quantity, 0);
const fullMeal = (plate: Plate) => {
  const courses = new Set(plate.map((item) => courseOf(item.dish)));
  return courses.has("main") && courses.has("side") && courses.has("dessert");
};

// A new emotion is a new line here. Earlier rules win when several apply.
const rules: Rule[] = [
  rule({
    on: "order",
    mood: "feast",
    line: "Dig in!",
    key: (e) => (e.stage === "delivered" ? "feast:" + e.id : undefined),
  }),
  rule({
    on: "order",
    mood: "waiting",
    line: "Smells good already.",
    key: (e) => (e.stage === "preparing" ? "waiting:" + e.id : undefined),
  }),
  rule({
    on: "order",
    mood: "success",
    line: "Order confirmed. Tiny chef dance!",
    key: (e) => (e.stage === "placed" ? "placed:" + e.id : undefined),
  }),
  // A cancelled order gets a quiet nod and no words.
  rule({
    on: "order",
    mood: "nod",
    key: (e) => (e.stage === "cancelled" ? "cancelled:" + e.id : undefined),
  }),
  rule({
    on: "dish_added",
    mood: "fireMouth",
    line: "Hot hot hot.",
    key: (e) =>
      e.heat !== null && e.heat >= SPICY ? "fire:" + e.id : undefined,
  }),
  rule({
    on: "dish_added",
    mood: "brainFreeze",
    line: "Brrr.",
    key: (e) => (isCold(e.dish) ? "freeze:" + e.id : undefined),
  }),
  rule({
    on: "dish_added",
    mood: "proudChef",
    line: "Chef's kiss.",
    key: (e) => (fullMeal(e.plate) ? "proud:" + e.cart : undefined),
  }),
  rule({
    on: "dish_added",
    mood: "foodComa",
    line: "Nap after this.",
    key: (e) =>
      portions(e.plate) >= FEAST_SIZE ? "coma:" + e.cart : undefined,
  }),
  rule({
    on: "dish_added",
    mood: "munching",
    line: "Quality check!",
    key: (e) => "munch:" + e.id,
  }),
  rule({
    on: "dishes_served",
    mood: "curious",
    line: "Something new?",
    key: (e, memory) =>
      memory.cuisines.size && e.cuisines.some((c) => !memory.cuisines.has(c))
        ? "sniff:" + e.id
        : undefined,
  }),
  rule({
    on: "dishes_served",
    mood: "drooling",
    line: "Oh, that one.",
    key: (e) => "drool:" + e.id,
  }),
  rule({
    on: "craving",
    mood: "hungry",
    line: "I'm feeling hungry.",
    key: (e) => "craving:" + e.id,
  }),
  rule({
    on: "mealtime",
    mood: "hungry",
    line: "I'm feeling hungry.",
    key: (e) => "meal:" + e.day + ":" + e.meal,
  }),
];

// Miso's reaction to one event, at most once per event.
export function react(
  event: MascotEvent,
  memory: Memory,
): { moment?: Moment; memory: Memory } {
  let moment: Moment | undefined;
  for (const r of rules) {
    if (r.on !== event.kind) continue;
    const key = r.key(event, memory);
    if (!key || memory.told.has(key)) continue;
    moment = { key, mood: r.mood, line: r.line };
    if (event.kind === "dish_added") moment.prop = propFor(event.dish);
    break;
  }
  return {
    moment,
    memory: {
      told: moment ? new Set(memory.told).add(moment.key) : memory.told,
      cuisines:
        event.kind === "dishes_served"
          ? new Set([...memory.cuisines, ...event.cuisines])
          : memory.cuisines,
    },
  };
}

// Gravest first. Credentials, approval, trouble and offline silence everything else.
const order: Situation[] = [
  "credentials",
  "approval",
  "trouble",
  "offline",
  "searching",
  "thinking",
  "asleep",
];
export function settle(now: Partial<Record<Situation, boolean>>): Situation {
  return order.find((s) => now[s]) ?? "resting";
}
const quiet: Partial<Record<Situation, Mood>> = {
  credentials: "attentive",
  approval: "attentive",
  trouble: "concerned",
  offline: "offline",
};
const ambient: Partial<Record<Situation, Mood>> = {
  searching: "searching",
  thinking: "thinking",
  asleep: "sleep",
};
export function present(
  situation: Situation,
  moment: Moment | undefined,
  muted: boolean,
): Presence {
  const hush = quiet[situation];
  if (hush) return { mood: hush, still: true };
  if (moment)
    return {
      mood: moment.mood,
      line: muted ? undefined : moment.line,
      prop: moment.prop,
      still: false,
    };
  return { mood: ambient[situation] ?? "idle", still: false };
}

export function voicesCraving(text: string) {
  return /\bhungry\b/i.test(text);
}
export function mealAt(hour: number): "lunch" | "dinner" | undefined {
  if (hour >= 12 && hour < 15) return "lunch";
  if (hour >= 19 && hour < 22) return "dinner";
}
