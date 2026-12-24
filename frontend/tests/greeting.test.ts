// @vitest-environment jsdom
import { createElement, createRef } from "react";
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Composer } from "../src/features/chat/Composer";
import { Conversation } from "../src/features/chat/Conversation";
import {
  GREETINGS,
  greeting,
  saveLanguage,
  usualStarter,
} from "../src/features/chat/greeting";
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

it("greets in English until Genie has read how the person writes", () => {
  expect(greeting()).toBe(GREETINGS.en);
  render(composer());
  expect(screen.getByText("Something spicy under ₹300")).toBeTruthy();
});
it("greets the way the person last wrote, also after a reload", () => {
  render(composer());
  act(() => saveLanguage("hinglish"));
  expect(screen.getByText("Kuch spicy ₹300 ke andar")).toBeTruthy();
  expect(screen.queryByText("Something spicy under ₹300")).toBeNull();
  expect(localStorage.getItem("twiggy-language")).toBe("hinglish");
  cleanup();
  render(composer());
  expect(screen.getByText("Kuch spicy ₹300 ke andar")).toBeTruthy();
});
it("keeps the language when a turn names none, and ignores an unknown one", () => {
  saveLanguage("hi");
  saveLanguage(null);
  expect(greeting()).toBe(GREETINGS.hi);
  localStorage.setItem("twiggy-language", "fr");
  expect(greeting()).toBe(GREETINGS.en);
});
it("has every text in each language", () => {
  for (const g of Object.values(GREETINGS)) {
    expect(g.starters).toHaveLength(3);
    expect(g.title && g.simulated && g.about).toBeTruthy();
  }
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

it("offers the usual order of this meal time in the person's language", () => {
  expect(usualStarter(remembered(basket), GREETINGS.en)).toBe(
    "My usual lunch: Dal Makhani, Butter Roti",
  );
  expect(usualStarter(remembered(basket), GREETINGS.hinglish)).toBe(
    "Mera usual lunch: Dal Makhani, Butter Roti",
  );
  expect(usualStarter(remembered(basket), GREETINGS.hi)).toBe(
    "मेरा रोज़ का लंच: Dal Makhani, Butter Roti",
  );
});
it("offers nothing when no order repeats or the meal time has no orders", () => {
  expect(usualStarter(remembered([]), GREETINGS.en)).toBeNull();
  expect(
    usualStarter({ ...remembered(basket), meal_now: "dinner" }, GREETINGS.en),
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
  saveLanguage("en");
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
      apply: vi.fn(),
      choose: vi.fn(),
      lock: vi.fn(),
      reviewControl: createRef<() => void>(),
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
