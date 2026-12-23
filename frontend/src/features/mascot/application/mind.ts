// Holds what Miso is showing right now. One small object per mounted mascot,
// read by the UI through subscribe and state. No store library is needed.
import type { Order } from "@/lib/generated/contracts";
import type { MascotEvent, Moment, Presence } from "../domain/mascot";
import { MOMENT_MS, NAP_MS, blank, present, react } from "../domain/rules";
import {
  eventsBetween,
  mealtimeEvent,
  orderEvent,
  situationIn,
  type Scene,
} from "./signals";

export type MascotState = Presence & { muted: boolean };
const MUTED = "twiggy.miso.muted";
const MEAL = "twiggy.miso.meal";
// Storage can be blocked. The mascot then simply forgets.
const stored = (key: string) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};
const store = (key: string, value: string) => {
  try {
    localStorage.setItem(key, value);
  } catch {}
};

const awake = new Set<Mind>();
// Orders are read in another part of the app. It passes on what it already fetched.
export function orderSeen(order: Order) {
  const event = orderEvent(order);
  if (event) for (const mind of awake) mind.report(event);
}

export class Mind {
  state: MascotState;
  private memory = blank;
  private scene?: Scene;
  private moment?: Moment;
  private asleep = false;
  private muted = stored(MUTED) === "1";
  private listeners = new Set<() => void>();
  private fade?: ReturnType<typeof setTimeout>;
  private nap?: ReturnType<typeof setTimeout>;

  constructor() {
    this.state = { mood: "idle", still: false, muted: this.muted };
    awake.add(this);
  }
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  // Called with the app's current state whenever it changes.
  observe(scene: Scene) {
    const events = eventsBetween(this.scene, scene);
    if (!this.scene) {
      const meal = mealtimeEvent(new Date());
      const key = meal && meal.kind === "mealtime" && meal.day + meal.meal;
      if (meal && key && stored(MEAL) !== key) {
        store(MEAL, key);
        events.push(meal);
      }
    }
    this.scene = scene;
    this.feel(events);
  }
  report(event: MascotEvent) {
    this.feel([event]);
  }
  toggleMute = () => {
    this.muted = !this.muted;
    store(MUTED, this.muted ? "1" : "0");
    this.show();
  };
  close() {
    clearTimeout(this.fade);
    clearTimeout(this.nap);
    awake.delete(this);
    this.listeners.clear();
  }
  private feel(events: MascotEvent[]) {
    let next: Moment | undefined;
    for (const event of events) {
      const felt = react(event, this.memory);
      this.memory = felt.memory;
      next = felt.moment ?? next;
    }
    if (next) {
      this.moment = next;
      clearTimeout(this.fade);
      this.fade = setTimeout(() => {
        this.moment = undefined;
        this.show();
      }, MOMENT_MS);
    }
    this.asleep = false;
    clearTimeout(this.nap);
    this.nap = setTimeout(() => {
      this.asleep = true;
      this.show();
    }, NAP_MS);
    this.show();
  }
  private show() {
    const situation = this.scene
      ? situationIn(this.scene, this.asleep)
      : "resting";
    const next = {
      ...present(situation, this.moment, this.muted),
      muted: this.muted,
    };
    const same = (Object.keys(next) as (keyof MascotState)[]).every(
      (k) => next[k] === this.state[k],
    );
    if (same && Object.keys(next).length === Object.keys(this.state).length)
      return;
    this.state = next;
    for (const listener of this.listeners) listener();
  }
}
