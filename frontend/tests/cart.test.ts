import { it, expect } from "vitest";
import { readFileSync } from "node:fs";
import type { Cart } from "../src/lib/generated/contracts";
import {
  add,
  budget,
  discard,
  edit,
  expected,
  accept,
  swap,
  update,
  canChoose,
} from "../src/features/cart/state";
const fixture = (name: string) =>
  JSON.parse(
    readFileSync(
      "../backend/tests/commerce/fixtures/" + name + ".json",
      "utf8",
    ),
  );
const cart: Cart = fixture("view_cart"),
  dish = fixture("get_menu").dishes[0];
it("quotes revision and keeps one logical key on retry", () => {
  const operation = add(cart, "D0001");
  expect(operation.headers["If-Match"]).toBe('"1"');
  expect(operation.body.cart_id).toBe(cart.cart_id);
  expect(operation.headers["Idempotency-Key"]).toBeTruthy();
  expect(add(cart, "D0001").headers).not.toEqual(operation.headers);
});
it("preserves quantities on atomic swap, merges duplicate lines and can empty a draft", () => {
  expect(swap(cart, "D0001", "D0002")).toEqual([
    { dish_id: "D0002", quantity: 2 },
  ]);
  expect(edit(cart, "D0001", 0).body.items).toEqual([]);
  expect(edit(cart, "D0001", 1).body.expected_cart_version).toBe(1);
});
it("allows authoritative refresh of equal versions but fences stale responses", () => {
  const current = { ...cart, cart_version: 2 };
  expect(accept(current, cart)).toBe(false);
  expect(accept(current, { ...current, fees_paise: 0 })).toBe(true);
  expect(accept(current, { ...current, cart_id: "old" })).toBe(false);
});
it("blocks unknown safety with exclusions, restricted and unaffordable choices", () => {
  expect(canChoose(cart, dish)).toBe(true);
  expect(
    canChoose(
      { ...cart, constraints: { excluded_allergens: ["peanut"] } },
      { ...dish, allergens: null },
    ),
  ).toBe(false);
  expect(canChoose(cart, { ...dish, availability: "RESTRICTED" })).toBe(false);
  expect(canChoose(cart, { ...dish, price_paise: 20001 })).toBe(false);
});
it("accepts server-eligible unknown allergen coverage only without exclusions", () => {
  const unknown = { ...dish, allergens: null };
  expect(canChoose(cart, unknown)).toBe(true);
  expect(canChoose(cart, { ...unknown, availability: "RESTRICTED" })).toBe(
    false,
  );
  expect(
    canChoose(
      { ...cart, constraints: { excluded_allergens: ["dairy"] } },
      dish,
    ),
  ).toBe(false);
});
it("prices a change to the cart's own lines from their unit prices", () => {
  const other = { ...cart.items[0], dish_id: "D0002", name: "Plain rice" };
  const two: Cart = {
    ...cart,
    items: [cart.items[0], other],
    subtotal_paise: 72000,
    total_paise: 76000,
  };
  const more = expected(two, edit(two, "D0001", 3))!;
  expect(more.items.map((i) => [i.quantity, i.line_total_paise])).toEqual([
    [3, 54000],
    [2, 36000],
  ]);
  expect(more.subtotal_paise).toBe(90000);
  // What the server added to the subtotal stays as it last said.
  expect(more.total_paise).toBe(94000);
  expect(more.cart_version).toBe(two.cart_version);
  const fewer = expected(two, edit(two, "D0001", 0))!;
  expect(fewer.items).toEqual([other]);
  expect(fewer.subtotal_paise).toBe(36000);
  expect(expected(two, update(two, []))!.items).toEqual([]);
});
it("expects nothing of a write whose result only the server can price", () => {
  expect(expected(cart, add(cart, "D0001"))).toBeUndefined();
  expect(
    expected(cart, update(cart, swap(cart, "D0001", "D0002"))),
  ).toBeUndefined();
  expect(expected(cart, discard(cart))).toBeUndefined();
  expect(expected(cart, budget(cart, 90000))).toBeUndefined();
});
