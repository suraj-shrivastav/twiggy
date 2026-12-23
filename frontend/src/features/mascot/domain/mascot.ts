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
  | "asleep"
  | "resting";

export type Plate = { dish: string; quantity: number }[];

// Something that really happened in the kitchen. Each carries an id so it is reacted to once.
export type MascotEvent =
  | { kind: "craving"; id: string }
  | { kind: "mealtime"; meal: "lunch" | "dinner"; day: string }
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
  | {
      kind: "order";
      id: string;
      stage: "placed" | "preparing" | "delivered" | "cancelled";
    };

// One short reaction: a face, maybe a line, maybe something to eat.
export type Moment = { key: string; mood: Mood; line?: string; prop?: Prop };

// What the screen shows. `still` means no motion at all.
export type Presence = {
  mood: Mood;
  line?: string;
  prop?: Prop;
  still: boolean;
};
