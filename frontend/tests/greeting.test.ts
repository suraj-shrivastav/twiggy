// @vitest-environment jsdom
import { createElement, createRef } from "react";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Composer } from "../src/features/chat/Composer";
import { Conversation } from "../src/features/chat/Conversation";
import { usualStarter } from "../src/features/chat/greeting";
import type { CheckoutControl } from "../src/features/checkout/useCheckout";
import type { Cart, Memory, ProfileView } from "../src/lib/generated/contracts";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";

// This Node build ships a partial localStorage that shadows jsdom's.
beforeEach(() => {
  const kept = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
const composer = () =>
  createElement(Composer, { send: () => {}, disabled: false, starters: true });

it("greets in English whatever language the person writes in", () => {
  render(composer());
  expect(screen.getByText("Something spicy under ₹300")).toBeTruthy();
});

const dish = (name: string, quantity: number) => ({
  dish_id: name,
  name,
  restaurant_name: "Spice Hub",
  quantity,
  times: 2,
});
const remembered = (usual: ReturnType<typeof dish>[]): Memory => ({
  meal_now: "lunch",
  habits: {
    orders_counted: 2,
    meals: [
      {
        meal: "lunch",
        orders: 2,
        usual,
        last: [dish("Idli", 1)],
        usual_spend_paise: null,
      },
    ],
  },
  preferences: [],
});
const basket = [dish("Dal Makhani", 1), dish("Butter Roti", 2)];

it("offers the usual order of this meal time", () => {
  expect(usualStarter(remembered(basket))).toBe(
    "My usual lunch: Dal Makhani, Butter Roti",
  );
});
it("offers nothing when no order repeats or the meal time has no orders", () => {
  expect(usualStarter(remembered([]))).toBeNull();
  expect(
    usualStarter({ ...remembered(basket), meal_now: "dinner" }),
  ).toBeNull();
});
it("shows the usual as the first starter", () => {
  render(
    createElement(Composer, {
      send: () => {},
      disabled: false,
      starters: true,
      usual: "My usual lunch: Dal Makhani",
    }),
  );
  expect(document.querySelector(".starters button")?.textContent).toBe(
    "My usual lunch: Dal Makhani",
  );
});
it("reads the memory for the empty chat only when the server keeps one", async () => {
  const api = new Api(vi.fn());
  const request = vi
    .spyOn(api, "request")
    .mockResolvedValue(remembered(basket));
  const chat = (memory: boolean) =>
    createElement(Conversation, {
      api,
      cart: cart as unknown as Cart,
      profile: { city: "Pune" } as ProfileView,
      disabled: false,
      refresh: vi.fn(),
      track: vi.fn(),
      apply: vi.fn(),
      choose: vi.fn(),
      lock: vi.fn(),
      control: createRef<CheckoutControl>(),
      checkout: vi.fn(),
      memory,
    });
  const { rerender } = render(chat(false));
  expect(request).not.toHaveBeenCalled();
  rerender(chat(true));
  expect(
    await screen.findByText("My usual lunch: Dal Makhani, Butter Roti"),
  ).toBeTruthy();
  expect(request).toHaveBeenCalledWith("/memory");
});
