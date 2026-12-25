import type { Prop } from "./food";

// Every face Miso can make.
export const MOODS = [
  "idle",
  "thinking",
  "searching",
  "attentive",
  "concerned",
  "offline",
  "sleep",
  "success",
  "nod",
  "hungry",
  "drooling",
  "munching",
  "fireMouth",
  "brainFreeze",
  "foodComa",
  "proudChef",
  "curious",
  "waiting",
  "feast",
  "cheeky",
  "watching",
  "lookout",
] as const;
export type Mood = (typeof MOODS)[number];

// What is going on around Miso right now. The first four ask for stillness.
export type Situation =
  | "credentials"
  | "approval"
  | "trouble"
  | "offline"
  | "searching"
  | "thinking"
  | "typing"
  | "asleep"
  | "resting";

export type Plate = { dish: string; quantity: number }[];

// Something that really happened in the kitchen. Each carries an id so it is reacted to once.
export type MascotEvent =
  // A message the person sent. `craving` is true when it speaks of hunger.
  | { kind: "said"; id: string; craving: boolean }
  // The pointer came over Miso. `turn` counts the pokes Miso answered.
  | { kind: "poke"; turn: number }
  | { kind: "mealtime"; meal: "lunch" | "dinner" | "midnight"; day: string }
  | { kind: "dishes_served"; id: string; cuisines: string[] }
  | {
      kind: "dish_added";
      id: string;
      cart: string;
      dish: string;
      // Spice level out of five, or null when the app never saw it.
      heat: number | null;
      plate: Plate;
    }
  // Dishes left a cart. One event for each change of the cart.
  | { kind: "dish_removed"; id: string }
  | {
      kind: "order";
      id: string;
      stage:
        | "scheduled"
        | "placed"
        | "accepted"
        | "preparing"
        | "onTheWay"
        | "delivered"
        | "cancelled";
    };

// One short reaction: a face, maybe a line, maybe something to eat.
// `ms` is how long it stays, when that is not the usual time.
export type Moment = {
  key: string;
  mood: Mood;
  line?: string;
  prop?: Prop;
  ms?: number;
};

// What the screen shows. `still` means no motion at all.
export type Presence = {
  mood: Mood;
  line?: string;
  prop?: Prop;
  still: boolean;
};
