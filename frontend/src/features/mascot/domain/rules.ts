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
// A reaction that is only a gesture, such as a nod at a message.
export const BRIEF_MS = 700;
// Miso watches the field for this long after the last key.
export const TYPING_MS = 1500;
// Without anything happening for this long, Miso naps.
export const NAP_MS = 120000;
const SPICY = 4;
const FEAST_SIZE = 5;

type Of<K extends MascotEvent["kind"]> = Extract<MascotEvent, { kind: K }>;
type Rule<K extends MascotEvent["kind"] = MascotEvent["kind"]> = {
  on: K;
  mood: Mood;
  line?: string | ((event: Of<K>) => string);
  ms?: number;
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

// What Miso thinks when poked, in turn.
const CHEEK = [
  "Hungry hu yaar.",
  "Feed me, chef.",
  "Kuch order karo na!",
  "Is it snack o'clock?",
  "Diet kal se.",
  "I can smell biryani.",
];

// A new emotion is a new line here. Earlier rules win when several apply.
const rules: Rule[] = [
  rule({
    on: "poke",
    mood: "cheeky",
    line: (e) => CHEEK[e.turn % CHEEK.length],
    key: (e) => "poke:" + e.turn,
  }),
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
    mood: "lookout",
    line: "Rider on the way!",
    key: (e) => (e.stage === "onTheWay" ? "rider:" + e.id : undefined),
  }),
  rule({
    on: "order",
    mood: "nod",
    line: "Chef said yes.",
    key: (e) => (e.stage === "accepted" ? "accepted:" + e.id : undefined),
  }),
  rule({
    on: "order",
    mood: "nod",
    line: "Noted for later.",
    key: (e) => (e.stage === "scheduled" ? "booked:" + e.id : undefined),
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
    on: "dish_removed",
    mood: "concerned",
    line: "Aww.",
    key: (e) => "gone:" + e.id,
  }),
  rule({
    on: "said",
    mood: "hungry",
    line: "I'm feeling hungry.",
    key: (e) => (e.craving ? "craving:" + e.id : undefined),
  }),
  // Any other message gets a nod: Miso heard it.
  rule({
    on: "said",
    mood: "nod",
    ms: BRIEF_MS,
    key: (e) => (e.craving ? undefined : "heard:" + e.id),
  }),
  rule({
    on: "mealtime",
    mood: "foodComa",
    line: "Midnight snack?",
    key: (e) => (e.meal === "midnight" ? "late:" + e.day : undefined),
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
    moment = {
      key,
      mood: r.mood,
      line: typeof r.line === "function" ? r.line(event) : r.line,
    };
    if (r.ms) moment.ms = r.ms;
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
  "typing",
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
  typing: "watching",
  asleep: "sleep",
};
export function present(
  situation: Situation,
  moment: Moment | undefined,
): Presence {
  const hush = quiet[situation];
  if (hush) return { mood: hush, still: true };
  if (moment)
    return {
      mood: moment.mood,
      line: moment.line,
      prop: moment.prop,
      still: false,
    };
  return { mood: ambient[situation] ?? "idle", still: false };
}

export function voicesCraving(text: string) {
  return /\bhungry\b/i.test(text);
}
export function mealAt(
  hour: number,
): "lunch" | "dinner" | "midnight" | undefined {
  if (hour >= 23 || hour < 3) return "midnight";
  if (hour >= 12 && hour < 15) return "lunch";
  if (hour >= 19 && hour < 22) return "dinner";
}
