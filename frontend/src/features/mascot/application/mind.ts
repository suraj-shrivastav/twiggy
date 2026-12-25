// Holds what Miso is showing right now. One small object per mounted mascot,
// read by the UI through subscribe and state. No store library is needed.
import type { Order } from "@/lib/generated/contracts";
import type { MascotEvent, Moment, Presence } from "../domain/mascot";
import {
  MOMENT_MS,
  NAP_MS,
  TYPING_MS,
  blank,
  present,
  react,
} from "../domain/rules";
import {
  eventsBetween,
  mealtimeEvent,
  orderEvent,
  situationIn,
  type OrderStatus,
  type Scene,
} from "./signals";

export type MascotState = Presence;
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

// A sheet over the page (settings, tokens, orders, a confirmation) asks for quiet.
const covered = () =>
  typeof document !== "undefined" && !!document.querySelector("dialog[open]");
const LOOK_MS = 400;

const awake = new Set<Mind>();
// Orders are read in another part of the app. It passes on what it already fetched.
export function orderSeen(order: Order) {
  const event = orderEvent(order);
  if (event) for (const mind of awake) mind.report(event);
}

// The app reads the person's orders on a timer. It passes each list on.
export function ordersListed(orders: OrderStatus[]) {
  for (const mind of awake) mind.listed(orders);
}
// The person typed in the chat field.
export function typingSeen() {
  for (const mind of awake) mind.typed();
}

export class Mind {
  state: MascotState;
  private memory = blank;
  private scene?: Scene;
  private moment?: Moment;
  private asleep = false;
  private listeners = new Set<() => void>();
  private fade?: ReturnType<typeof setTimeout>;
  private nap?: ReturnType<typeof setTimeout>;
  private hidden = false;
  // A reaction that happened under a sheet, kept until the sheet closes.
  private held?: Moment;
  private look?: ReturnType<typeof setInterval>;
  private pokes = 0;
  private typing = false;
  private pause?: ReturnType<typeof setTimeout>;
  // The status of each order in the last list, once a list was read.
  private statuses?: Map<string, string>;

  constructor() {
    this.state = { mood: "idle", still: false };
  }
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  // Called with the app's current state whenever it changes.
  observe(scene: Scene) {
    // Awake from the first look, not from birth: React may build a mind it
    // never mounts, and may close one and go on using it.
    awake.add(this);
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
  // A poke is answered with the next thought, once the last one is gone.
  poke = () => {
    if (this.moment?.mood === "cheeky") return;
    this.report({ kind: "poke", turn: this.pokes++ });
  };
  // The first list says what is already there, so it causes nothing.
  listed(orders: OrderStatus[]) {
    const first = !this.statuses;
    const statuses = (this.statuses ??= new Map());
    const events: MascotEvent[] = [];
    for (const order of orders) {
      const event = orderEvent(order);
      if (!first && event && statuses.get(order.order_id) !== order.status)
        events.push(event);
      statuses.set(order.order_id, order.status);
    }
    if (events.length) this.feel(events);
  }
  typed() {
    this.typing = true;
    clearTimeout(this.pause);
    this.pause = setTimeout(() => {
      this.typing = false;
      this.show();
    }, TYPING_MS);
    this.feel([]);
  }
  close() {
    clearTimeout(this.pause);
    clearTimeout(this.fade);
    clearTimeout(this.nap);
    clearInterval(this.look);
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
    this.hidden = covered();
    if (this.hidden) {
      this.held = next ?? this.held;
      // Only looks at the page, and only while a sheet is open.
      this.look ??= setInterval(() => {
        if (covered()) return;
        clearInterval(this.look);
        this.look = undefined;
        this.hidden = false;
        const kept = this.held;
        this.held = undefined;
        if (kept) this.react(kept);
        this.show();
      }, LOOK_MS);
    } else if (next) this.react(next);
    this.asleep = false;
    clearTimeout(this.nap);
    this.nap = setTimeout(() => {
      this.asleep = true;
      this.show();
    }, NAP_MS);
    this.show();
  }
  private react(moment: Moment) {
    this.moment = moment;
    clearTimeout(this.fade);
    this.fade = setTimeout(() => {
      this.moment = undefined;
      this.show();
    }, moment.ms ?? MOMENT_MS);
  }
  private show() {
    const situation = this.hidden
      ? "credentials"
      : this.scene
        ? situationIn(this.scene, { asleep: this.asleep, typing: this.typing })
        : "resting";
    const next = present(situation, this.moment);
    const same = (Object.keys(next) as (keyof MascotState)[]).every(
      (k) => next[k] === this.state[k],
    );
    if (same && Object.keys(next).length === Object.keys(this.state).length)
      return;
    this.state = next;
    for (const listener of this.listeners) listener();
  }
}
