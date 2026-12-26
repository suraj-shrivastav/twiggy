// @vitest-environment jsdom
import { createElement } from "react";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { themeScript } from "../src/lib/theme";
import { ThemeToggle } from "../src/components/ThemeToggle";

let light = false;
let deviceChanged = () => {};
// This environment has no storage of its own.
function storage() {
  const kept = new Map<string, string>();
  return {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
  };
}
beforeEach(() => {
  light = false;
  vi.stubGlobal("localStorage", storage());
  vi.stubGlobal("matchMedia", () => ({
    get matches() {
      return light;
    },
    addEventListener: (_: string, listener: () => void) => {
      deviceChanged = listener;
    },
  }));
});
afterEach(() => {
  cleanup();
  delete document.documentElement.dataset.theme;
  vi.unstubAllGlobals();
});
const theme = () => document.documentElement.dataset.theme;
const load = () => new Function(themeScript)();

it("follows the device until the person chooses", () => {
  load();
  expect(theme()).toBe("dark");
  light = true;
  deviceChanged();
  expect(theme()).toBe("light");
});
it("keeps the person's choice over the device", () => {
  load();
  render(createElement(ThemeToggle));
  fireEvent.click(screen.getByRole("button", { name: "Light mode" }));
  expect(theme()).toBe("light");
  deviceChanged();
  expect(theme()).toBe("light");
  delete document.documentElement.dataset.theme;
  load();
  expect(theme()).toBe("light");
});
it("offers the other theme after a change", async () => {
  load();
  render(createElement(ThemeToggle));
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Light mode" }));
  });
  fireEvent.click(screen.getByRole("button", { name: "Dark mode" }));
  expect(theme()).toBe("dark");
});
it("still switches where the browser refuses storage", () => {
  vi.stubGlobal("localStorage", {
    getItem: () => {
      throw new Error("blocked");
    },
    setItem: () => {
      throw new Error("blocked");
    },
  });
  load();
  render(createElement(ThemeToggle));
  fireEvent.click(screen.getByRole("button", { name: "Light mode" }));
  expect(theme()).toBe("light");
});
