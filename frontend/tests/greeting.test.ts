// @vitest-environment jsdom
import { createElement } from "react";
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Composer } from "../src/features/chat/Composer";
import {
  GREETINGS,
  greeting,
  saveLanguage,
} from "../src/features/chat/greeting";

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
