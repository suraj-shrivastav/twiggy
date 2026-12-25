// The one place that knows the rest of the app. It turns what the app already
// holds into the mascot's own events. It asks the server for nothing.
import type { Cart, Order, StreamEvent } from "@/lib/generated/contracts";
import type { MascotEvent, Situation } from "../domain/mascot";
import { mealAt, settle, voicesCraving } from "../domain/rules";

export type Scene = {
  cart: Cart;
  history: { id: string; text?: string; events: StreamEvent[] }[];
  // A turn is running.
  busy: boolean;
  // A review or a replacement offer is waiting for the person's answer.
  approval: boolean;
  // An error is on screen, or the last result is uncertain.
  trouble: boolean;
  // The cart is stale or being checked against the server.
  offline: boolean;
  // The order this conversation just placed, as the server reported it.
  order?: Order;
};

const cardsIn = (scene: Scene) =>
  scene.history
    .flatMap((turn) => turn.events)
    .flatMap((e) => (e.type === "recommendations" ? [e.payload] : []));

const stages: Partial<
  Record<Order["status"], Extract<MascotEvent, { kind: "order" }>["stage"]>
> = {
  SCHEDULED: "scheduled",
  PLACED: "placed",
  ACCEPTED: "accepted",
  PREPARING: "preparing",
  OUT_FOR_DELIVERY: "onTheWay",
  DELIVERED: "delivered",
  CANCELLED: "cancelled",
};
// All the mascot reads of an order.
export type OrderStatus = Pick<Order, "order_id" | "status">;
export function orderEvent(order: OrderStatus): MascotEvent | undefined {
  const stage = stages[order.status];
  return stage && { kind: "order", id: order.order_id, stage };
}
export function mealtimeEvent(now: Date): MascotEvent | undefined {
  const meal = mealAt(now.getHours());
  return meal && { kind: "mealtime", meal, day: now.toDateString() };
}

// What happened between two looks at the app. The first look reports nothing:
// Miso does not react to a cart or a chat that was already there.
export function eventsBetween(
  before: Scene | undefined,
  after: Scene,
): MascotEvent[] {
  if (!before) return [];
  const events: MascotEvent[] = [];
  const heard = new Set(before.history.map((turn) => turn.id));
  for (const turn of after.history)
    if (!heard.has(turn.id) && turn.text)
      events.push({
        kind: "said",
        id: turn.id,
        craving: voicesCraving(turn.text),
      });

  const served = new Set(cardsIn(before).map((r) => r.recommendation_id));
  for (const r of cardsIn(after))
    if (!served.has(r.recommendation_id))
      events.push({
        kind: "dishes_served",
        id: r.recommendation_id,
        cuisines: [...new Set(r.cards.map((c) => c.restaurant.cuisine))],
      });

  const sameCart = before.cart.cart_id === after.cart.cart_id;
  const had = new Map(
    sameCart ? before.cart.items.map((i) => [i.dish_id, i.quantity]) : [],
  );
  const left = new Map(after.cart.items.map((i) => [i.dish_id, i.quantity]));
  if ([...had].some(([dish, quantity]) => (left.get(dish) ?? 0) < quantity))
    events.push({
      kind: "dish_removed",
      id: after.cart.cart_id + ":" + after.cart.cart_version,
    });
  const plate = after.cart.items.map((i) => ({
    dish: i.name,
    quantity: i.quantity,
  }));
  for (const item of after.cart.items)
    if (item.quantity > (had.get(item.dish_id) ?? 0))
      events.push({
        kind: "dish_added",
        id: [after.cart.cart_id, after.cart.cart_version, item.dish_id].join(
          ":",
        ),
        cart: after.cart.cart_id,
        dish: item.name,
        heat:
          cardsIn(after)
            .flatMap((r) => r.cards)
            .find((c) => c.dish.dish_id === item.dish_id)?.dish.spice_level ??
          null,
        plate,
      });

  if (
    after.order &&
    (after.order.order_id !== before.order?.order_id ||
      after.order.status !== before.order?.status)
  ) {
    const event = orderEvent(after.order);
    if (event) events.push(event);
  }
  return events;
}

export function situationIn(
  scene: Scene,
  now: { asleep: boolean; typing: boolean },
): Situation {
  const running = new Map<string, string>();
  for (const e of scene.history.at(-1)?.events ?? []) {
    if (e.type === "tool_started")
      running.set(e.payload.call_id, e.payload.label);
    if (e.type === "tool_finished") running.delete(e.payload.call_id);
  }
  const searching =
    scene.busy &&
    [...running.values()].some((label) => /search|menu|find|look/i.test(label));
  return settle({
    approval: scene.approval,
    trouble: scene.trouble,
    offline: scene.offline,
    searching,
    thinking: scene.busy,
    typing: now.typing,
    asleep: now.asleep,
  });
}
