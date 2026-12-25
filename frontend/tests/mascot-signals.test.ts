// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  eventsBetween,
  orderEvent,
  situationIn,
  type Scene,
} from "../src/features/mascot/application/signals";
import {
  Mind,
  ordersListed,
  orderSeen,
  typingSeen,
} from "../src/features/mascot/application/mind";
import {
  BRIEF_MS,
  MOMENT_MS,
  TYPING_MS,
} from "../src/features/mascot/domain/rules";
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
  expect(events).toEqual([{ kind: "said", id: "t1", craving: true }]);
  expect(
    eventsBetween(
      scene(),
      scene({ history: [{ id: "t2", text: "dinner ideas", events: [] }] }),
    ),
  ).toEqual([{ kind: "said", id: "t2", craving: false }]);
  expect(
    eventsBetween(scene(), scene({ history: [{ id: "t3", events: [] }] })),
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
it("counts a higher quantity as an add, and a lower one as a dish gone", () => {
  const one = scene({ cart: { ...cart, items: [line("D1", "Kulfi")] } });
  const two = scene({
    cart: { ...cart, cart_version: 2, items: [line("D1", "Kulfi", 2)] },
  });
  expect(eventsBetween(one, two)).toHaveLength(1);
  const three = scene({ cart: { ...cart, cart_version: 3, items: [] } });
  expect(eventsBetween(two, one)).toEqual([
    { kind: "dish_removed", id: "c1:1" },
  ]);
  expect(eventsBetween(two, three)).toEqual([
    { kind: "dish_removed", id: "c1:3" },
  ]);
  const other = scene({ cart: { ...cart, cart_id: "c2", items: [] } });
  expect(eventsBetween(two, other)).toEqual([]);
});
it("reads an order's stage from its status", () => {
  expect(orderEvent(order("PREPARING"))).toEqual({
    kind: "order",
    id: "o1",
    stage: "preparing",
  });
  expect(orderEvent(order("DELIVERED"))?.kind).toBe("order");
  expect(orderEvent(order("OUT_FOR_DELIVERY"))).toMatchObject({
    stage: "onTheWay",
  });
  expect(orderEvent(order("ACCEPTED"))).toMatchObject({ stage: "accepted" });
  expect(orderEvent(order("SCHEDULED"))).toMatchObject({ stage: "scheduled" });
  expect(orderEvent(order("ACTION_REQUIRED"))).toBeUndefined();
  expect(
    eventsBetween(scene(), scene({ order: order("PLACED") })),
  ).toMatchObject([{ kind: "order", stage: "placed" }]);
});
it("names the situation from what the app is doing", () => {
  expect(
    situationIn(scene({ approval: true, busy: true }), {
      asleep: false,
      typing: false,
    }),
  ).toBe("approval");
  expect(
    situationIn(scene({ trouble: true }), { asleep: false, typing: false }),
  ).toBe("trouble");
  expect(
    situationIn(scene({ offline: true }), { asleep: false, typing: false }),
  ).toBe("offline");
  expect(
    situationIn(scene({ busy: true }), { asleep: false, typing: false }),
  ).toBe("thinking");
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
  expect(situationIn(searching, { asleep: false, typing: false })).toBe(
    "searching",
  );
  expect(situationIn(scene(), { asleep: true, typing: false })).toBe("asleep");
  expect(situationIn(scene(), { asleep: false, typing: false })).toBe(
    "resting",
  );
  expect(situationIn(scene(), { asleep: false, typing: true })).toBe("typing");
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
it("is cheeky when poked, with a new line once the last one is gone, and still while an approval is on screen", () => {
  const mind = new Mind();
  mind.observe(scene());
  mind.poke();
  expect(mind.state.mood).toBe("cheeky");
  const said = mind.state.line;
  expect(said).toBeTruthy();
  vi.advanceTimersByTime(MOMENT_MS - 100);
  mind.poke();
  expect(mind.state).toMatchObject({ mood: "cheeky", line: said });
  vi.advanceTimersByTime(100);
  expect(mind.state.mood).toBe("idle");
  mind.poke();
  expect(mind.state.mood).toBe("cheeky");
  expect(mind.state.line).not.toBe(said);
  vi.advanceTimersByTime(MOMENT_MS);
  mind.observe(scene({ approval: true }));
  mind.poke();
  expect(mind.state).toMatchObject({ mood: "attentive", still: true });
  mind.close();
});
it("nods when a message is sent, then gets on with thinking", () => {
  const mind = new Mind();
  mind.observe(scene());
  mind.observe(
    scene({
      busy: true,
      history: [{ id: "t1", text: "dinner ideas", events: [] }],
    }),
  );
  expect(mind.state.mood).toBe("nod");
  vi.advanceTimersByTime(BRIEF_MS);
  expect(mind.state.mood).toBe("thinking");
  mind.close();
});
it("follows an order from one list to the next, and says nothing about the first list", () => {
  const mind = new Mind();
  mind.observe(scene());
  ordersListed([order("PREPARING")]);
  expect(mind.state.mood).toBe("idle");
  ordersListed([order("OUT_FOR_DELIVERY")]);
  expect(mind.state).toMatchObject({
    mood: "lookout",
    line: "Rider on the way!",
  });
  vi.advanceTimersByTime(MOMENT_MS);
  ordersListed([order("OUT_FOR_DELIVERY")]);
  expect(mind.state.mood).toBe("idle");
  mind.close();
});
it("watches the field while the person types, and stops soon after", () => {
  const mind = new Mind();
  mind.observe(scene());
  typingSeen();
  expect(mind.state.mood).toBe("watching");
  vi.advanceTimersByTime(TYPING_MS - 100);
  typingSeen();
  vi.advanceTimersByTime(TYPING_MS - 100);
  expect(mind.state.mood).toBe("watching");
  vi.advanceTimersByTime(100);
  expect(mind.state.mood).toBe("idle");
  mind.observe(scene({ approval: true }));
  typingSeen();
  expect(mind.state).toMatchObject({ mood: "attentive", still: true });
  mind.close();
});
it("still hears the app after React closed it and went on using it", () => {
  const unused = new Mind();
  const mind = new Mind();
  mind.observe(scene());
  mind.close();
  mind.observe(scene());
  typingSeen();
  expect(mind.state.mood).toBe("watching");
  expect(unused.state.mood).toBe("idle");
  mind.close();
});
