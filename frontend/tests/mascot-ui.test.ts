// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render } from "@testing-library/react";
import { MOODS } from "../src/features/mascot/domain/mascot";
import { PROPS } from "../src/features/mascot/domain/food";
import { faces } from "../src/features/mascot/ui/faces";
import { Miso } from "../src/features/mascot/ui/Miso";
import Dock from "../src/features/mascot/ui/Dock";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

it("has its own face for every mood", () => {
  for (const mood of MOODS) expect(faces[mood], mood).toBeTruthy();
  const food = [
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
  const seen = new Set(food.map((mood) => JSON.stringify(faces[mood])));
  expect(seen.size).toBe(food.length);
});
it("draws every mood on the same body, toque and neckerchief included", () => {
  for (const mood of MOODS) {
    const { container } = render(createElement(Miso, { mood }));
    const svg = container.querySelector("svg.miso")!;
    expect(svg.getAttribute("aria-hidden"), mood).toBe("true");
    expect(svg.querySelectorAll(".miso-hat").length, mood).toBe(4);
    expect(svg.querySelectorAll(".miso-scarf").length, mood).toBeGreaterThan(2);
    cleanup();
  }
});
it("draws each prop as its own layer in Miso's paws", () => {
  const drawn = new Set<string>();
  for (const prop of PROPS) {
    const { container } = render(
      createElement(Miso, { mood: "munching", prop }),
    );
    const layer = container.querySelector('[data-prop="' + prop + '"]');
    expect(layer, prop).toBeTruthy();
    expect(container.querySelectorAll("[data-prop]").length, prop).toBe(1);
    expect(container.querySelectorAll(".miso-hat").length, prop).toBe(4);
    drawn.add(layer!.innerHTML);
    cleanup();
  }
  expect(drawn.size).toBe(PROPS.length);
  const { container } = render(createElement(Miso, { mood: "munching" }));
  expect(container.querySelector("[data-prop]")).toBeNull();
});
it("thinks a cheeky line when the pointer comes over Miso", () => {
  // Mid afternoon: at a meal time Miso speaks before any pointer comes.
  vi.useFakeTimers();
  vi.setSystemTime(new Date(2026, 11, 23, 16, 0));
  const { container } = render(
    createElement(Dock, {
      cart: {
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
      },
      history: [],
      busy: false,
      approval: false,
      trouble: false,
      offline: false,
    }),
  );
  expect(container.querySelector(".mascot-bubble")).toBeNull();
  fireEvent.pointerEnter(container.querySelector(".mascot-figure")!);
  expect(container.querySelector(".mascot-bubble")?.textContent).toBeTruthy();
  expect(container.querySelector(".mascot")?.getAttribute("data-mood")).toBe(
    "cheeky",
  );
});
it("looks down at the field with the eyes of the watching face", () => {
  const y = (mood: "idle" | "watching") =>
    Number(
      render(createElement(Miso, { mood }))
        .container.querySelector(".miso-ink")!
        .getAttribute("cy"),
    );
  expect(y("watching")).toBeGreaterThan(y("idle"));
});
