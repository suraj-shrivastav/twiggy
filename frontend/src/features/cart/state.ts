import type {
  Cart,
  Dish,
  WebAddInput,
  WebUpdateInput,
  BudgetApprovalInput,
  DiscardInput,
  ItemInput,
} from "../../lib/generated/contracts";
export const accept = (current: Cart, next: Cart) =>
  current.cart_id === next.cart_id && next.cart_version >= current.cart_version;
function version(c: Cart) {
  return {
    cart_id: c.cart_id,
    expected_cart_version: c.cart_version,
    idempotency_key: crypto.randomUUID(),
  };
}
export function add(c: Cart, dish_id: string, replace_cart = false) {
  const body: WebAddInput = {
    dish_id,
    cart_id: c.cart_id,
    quantity: 1,
    replace_cart,
  };
  return {
    path: "/cart/items",
    method: "POST",
    body,
    headers: {
      "If-Match": '"' + c.cart_version + '"',
      "Idempotency-Key": crypto.randomUUID(),
    },
  };
}
export function update(c: Cart, items: ItemInput[]) {
  const body: WebUpdateInput = { ...version(c), items };
  return { path: "/cart", method: "PUT", body };
}
export function edit(c: Cart, id: string, count: number) {
  return update(
    c,
    c.items
      .map(({ dish_id, quantity }) => ({
        dish_id,
        quantity: dish_id === id ? count : quantity,
      }))
      .filter((i) => i.quantity > 0),
  );
}
export function swap(c: Cart, id: string, target: string) {
  const items = new Map<string, number>();
  for (const item of c.items) {
    const key = item.dish_id === id ? target : item.dish_id;
    items.set(key, (items.get(key) ?? 0) + item.quantity);
  }
  return Array.from(items, ([dish_id, quantity]) => ({ dish_id, quantity }));
}
export function discard(c: Cart) {
  const body: DiscardInput = version(c);
  return { path: "/cart/discard", method: "POST", body };
}
export function budget(c: Cart, new_cap_paise: number) {
  const body: BudgetApprovalInput = { ...version(c), new_cap_paise };
  return { path: "/cart/budget-approval", method: "POST", body };
}
export type Write = ReturnType<
  typeof add | typeof update | typeof discard | typeof budget
>;
// The cart a write should leave, to draw until the server answers. Only a change to
// lines the cart already has is expected: their unit prices are the server's own.
// A new dish, the fees, the ETA and the blockers are for the server to say.
export function expected(c: Cart, w: Write): Cart | undefined {
  if (!("items" in w.body)) return;
  const items: Cart["items"] = [];
  for (const { dish_id, quantity } of w.body.items) {
    const line = c.items.find((i) => i.dish_id === dish_id);
    if (!line) return;
    const line_total_paise = line.unit_price_paise * quantity;
    items.push({ ...line, quantity, line_total_paise });
  }
  const subtotal_paise = items.reduce((sum, i) => sum + i.line_total_paise, 0);
  return {
    ...c,
    items,
    subtotal_paise,
    total_paise: c.total_paise - c.subtotal_paise + subtotal_paise,
  };
}
export function canChoose(
  c: Cart,
  d: Dish,
  outgoing?: Cart["items"][number],
  replace = false,
) {
  const cost =
    (replace ? 0 : c.total_paise - (outgoing?.line_total_paise ?? 0)) +
    d.price_paise * (outgoing?.quantity ?? 1);
  const max = c.constraints.max_eta_minutes;
  const exclusions = c.constraints.excluded_allergens ?? [];
  const allergenMatch =
    !exclusions.length ||
    (d.allergens !== null && !d.allergens.some((a) => exclusions.includes(a)));
  return (
    d.availability === "AVAILABLE" &&
    d.veg_type !== null &&
    allergenMatch &&
    (max == null || (d.eta_minutes !== null && d.eta_minutes <= max)) &&
    cost <= c.max_total_paise
  );
}
