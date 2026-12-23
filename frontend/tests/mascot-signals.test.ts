// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  eventsBetween,
  orderEvent,
  situationIn,
  type Scene,
} from "../src/features/mascot/application/signals";
import { Mind, orderSeen } from "../src/features/mascot/application/mind";
import type { Cart, Order, StreamEvent } from "../src/lib/generated/contracts";

const cart: Cart = {
  blockers: [],
  cart_id: "c1",
  cart_version: 1,
  constraints: {},
  eta_minutes: null,
  fees_paise: 0,
  items: [],
  max_total_paise: 60000,
  restaurant_id: null,
  subtotal_paise: 0,
  total_paise: 0,
};
const line = (dish_id: string, name: string, quantity = 1) => ({
  dish_id,
  name,
  quantity,
  unit_price_paise: 100,
  line_total_paise: 100 * quantity,
});
const scene = (over: Partial<Scene> = {}): Scene => ({
  cart,
  history: [],
  busy: false,
  approval: false,
  trouble: false,
  offline: false,
  ...over,
});
const base = { turn_id: "t1", conversation_id: "v1" };
const cards = (id: string, cuisine: string, spice: number | null) =>
  ({
    ...base,
    seq: 1,
    type: "recommendations",
    payload: {
      recommendation_id: id,
      cards: [
        {
          rank: 1,
          reason: "",
          restaurant: {
            restaurant_id: "R1",
            name: "R",
            city: "Pune",
            cuisine,
            rating: 4,
            is_open: true,
          },
          dish: {
            dish_id: "D1",
            name: "Egg Biryani",
            spice_level: spice,
            allergens: [],
            availability: "AVAILABLE",
            eta_minutes: null,
            jain_friendly: null,
            prep_minutes: null,
            price_paise: 100,
            veg_type: "egg",
          },
        },
      ],
    },
  }) as StreamEvent;
const order = (status: Order["status"]) =>
  ({ order_id: "o1", status }) as Order;

it("says nothing about what was already there when Miso arrives", () => {
  const first = scene({
    cart: { ...cart, items: [line("D1", "Egg Biryani")] },
    history: [
      { id: "t1", text: "hungry", events: [cards("r1", "Biryani", 4)] },
    ],
  });
  expect(eventsBetween(undefined, first)).toEqual([]);
});
it("hears a craving in a message the person sent", () => {
  const events = eventsBetween(
    scene(),
    scene({ history: [{ id: "t1", text: "I'm hungry", events: [] }] }),
  );
  expect(events).toEqual([{ kind: "craving", id: "t1" }]);
  expect(
    eventsBetween(
      scene(),
      scene({ history: [{ id: "t2", text: "dinner ideas", events: [] }] }),
    ),
  ).toEqual([]);
});
it("sees dish cards once, with their cuisines", () => {
  const before = scene({ history: [{ id: "t1", text: "x", events: [] }] });
  const after = scene({
    history: [{ id: "t1", text: "x", events: [cards("r1", "Biryani", 2)] }],
  });
  expect(eventsBetween(before, after)).toEqual([
    { kind: "dishes_served", id: "r1", cuisines: ["Biryani"] },
  ]);
  expect(eventsBetween(after, after)).toEqual([]);
});
it("sees a dish added, with its heat only when a card showed it", () => {
  const history = [
    { id: "t1", text: "x", events: [cards("r1", "Biryani", 4)] },
  ];
  const before = scene({ history });
  const added = {
    ...cart,
    cart_version: 2,
    items: [line("D1", "Egg Biryani")],
  };
  expect(eventsBetween(before, scene({ history, cart: added }))).toEqual([
    {
      kind: "dish_added",
      id: "c1:2:D1",
      cart: "c1",
      dish: "Egg Biryani",
      heat: 4,
      plate: [{ dish: "Egg Biryani", quantity: 1 }],
    },
  ]);
  const unseen = { ...cart, cart_version: 2, items: [line("D9", "Kulfi")] };
  expect(eventsBetween(scene(), scene({ cart: unseen }))[0]).toMatchObject({
    dish: "Kulfi",
    heat: null,
  });
});
it("counts a higher quantity as an add, and a lower one as nothing", () => {
  const one = scene({ cart: { ...cart, items: [line("D1", "Kulfi")] } });
  const two = scene({
    cart: { ...cart, cart_version: 2, items: [line("D1", "Kulfi", 2)] },
  });
  expect(eventsBetween(one, two)).toHaveLength(1);
  expect(eventsBetween(two, one)).toEqual([]);
});
it("reads an order's stage from its status", () => {
  expect(orderEvent(order("PREPARING"))).toEqual({
    kind: "order",
    id: "o1",
    stage: "preparing",
  });
  expect(orderEvent(order("DELIVERED"))?.kind).toBe("order");
  expect(orderEvent(order("OUT_FOR_DELIVERY"))).toBeUndefined();
  expect(
    eventsBetween(scene(), scene({ order: order("PLACED") })),
  ).toMatchObject([{ kind: "order", stage: "placed" }]);
});
it("names the situation from what the app is doing", () => {
  expect(situationIn(scene({ approval: true, busy: true }), false)).toBe(
    "approval",
  );
  expect(situationIn(scene({ trouble: true }), false)).toBe("trouble");
  expect(situationIn(scene({ offline: true }), false)).toBe("offline");
  expect(situationIn(scene({ busy: true }), false)).toBe("thinking");
  const searching = scene({
    busy: true,
    history: [
      {
        id: "t1",
        events: [
          {
            ...base,
            seq: 1,
            type: "tool_started",
            payload: { call_id: "k", label: "Searching menus" },
          },
        ],
      },
    ],
  });
  expect(situationIn(searching, false)).toBe("searching");
  expect(situationIn(scene(), true)).toBe("asleep");
  expect(situationIn(scene(), false)).toBe("resting");
});

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date(2026, 11, 23, 16, 0));
  // This Node build ships a partial localStorage that shadows jsdom's.
  const kept = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (k: string) => kept.get(k) ?? null,
    setItem: (k: string, v: string) => void kept.set(k, v),
  });
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const withDish = scene({
  cart: { ...cart, cart_version: 2, items: [line("D1", "Masala Dosa")] },
});
it("reacts for a moment, then returns to rest", () => {
  const mind = new Mind();
  mind.observe(scene());
  expect(mind.state.mood).toBe("idle");
  mind.observe(withDish);
  expect(mind.state).toMatchObject({
    mood: "munching",
    line: "Quality check!",
    prop: "southIndian",
  });
  vi.advanceTimersByTime(5000);
  expect(mind.state.mood).toBe("idle");
  mind.observe(withDish);
  expect(mind.state.mood).toBe("idle");
  mind.close();
});
it("stays still and silent while an approval is on screen", () => {
  const mind = new Mind();
  mind.observe(scene());
  mind.observe({ ...withDish, approval: true });
  expect(mind.state).toMatchObject({ mood: "attentive", still: true });
  expect(mind.state.line).toBeUndefined();
  mind.close();
});
it("is hungry at lunch, once a day", () => {
  vi.setSystemTime(new Date(2026, 11, 23, 13, 0));
  const mind = new Mind();
  mind.observe(scene());
  expect(mind.state).toMatchObject({
    mood: "hungry",
    line: "I'm feeling hungry.",
  });
  mind.close();
  const again = new Mind();
  again.observe(scene());
  expect(again.state.mood).toBe("idle");
  again.close();
});
it("keeps a mute choice and tells its listeners", () => {
  const mind = new Mind();
  const heard = vi.fn();
  mind.subscribe(heard);
  mind.observe(scene());
  mind.toggleMute();
  expect(heard).toHaveBeenCalled();
  mind.observe(withDish);
  expect(mind.state).toMatchObject({ mood: "munching", muted: true });
  expect(mind.state.line).toBeUndefined();
  mind.close();
  expect(new Mind().state.muted).toBe(true);
});
it("naps after a long quiet and wakes when something happens", () => {
  const mind = new Mind();
  mind.observe(scene());
  vi.advanceTimersByTime(130000);
  expect(mind.state.mood).toBe("sleep");
  mind.observe(withDish);
  expect(mind.state.mood).toBe("munching");
  mind.close();
});
it("hears about an order seen elsewhere in the app", () => {
  const mind = new Mind();
  mind.observe(scene());
  orderSeen(order("DELIVERED"));
  expect(mind.state).toMatchObject({ mood: "feast", line: "Dig in!" });
  mind.close();
  orderSeen(order("PREPARING"));
  expect(mind.state.mood).toBe("feast");
});
it("holds a reaction while a sheet covers the page, then shows it", () => {
  const sheet = document.createElement("dialog");
  sheet.setAttribute("open", "");
  document.body.append(sheet);
  const mind = new Mind();
  mind.observe(scene());
  mind.observe(withDish);
  expect(mind.state).toMatchObject({ mood: "attentive", still: true });
  expect(mind.state.line).toBeUndefined();
  vi.advanceTimersByTime(10000);
  expect(mind.state.mood).toBe("attentive");
  sheet.remove();
  vi.advanceTimersByTime(500);
  expect(mind.state).toMatchObject({
    mood: "munching",
    line: "Quality check!",
  });
  vi.advanceTimersByTime(5000);
  expect(mind.state.mood).toBe("idle");
  mind.close();
});
