// @vitest-environment jsdom
import { createElement } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { MemoryPanel, habitLines } from "../src/features/account/MemoryPanel";
import type { Memory } from "../src/lib/generated/contracts";

const dish = (name: string, quantity: number, restaurant_name: string) => ({
  dish_id: name,
  name,
  restaurant_name,
  quantity,
  times: 2,
});
const remembered = (over: Partial<Memory> = {}): Memory => ({
  meal_now: "lunch",
  habits: { orders_counted: 0, meals: [] },
  preferences: [],
  ...over,
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
it("says the usual order of a meal time, or the last one when none repeats", () => {
  const usual = [
    dish("Dal Makhani", 1, "Spice Hub"),
    dish("Butter Roti", 2, "Spice Hub"),
  ];
  const memory = remembered({
    habits: {
      orders_counted: 3,
      meals: [
        {
          meal: "lunch",
          orders: 2,
          usual,
          last: usual,
          usual_spend_paise: 30000,
        },
        {
          meal: "dinner",
          orders: 1,
          usual: [],
          last: [dish("Idli", 1, "Tiffin")],
          usual_spend_paise: null,
        },
      ],
    },
  });
  expect(habitLines(memory)).toEqual([
    "Lunch: usually 1 Dal Makhani, 2 Butter Roti from Spice Hub, about ₹300",
    "Dinner: last ordered 1 Idli from Tiffin",
  ]);
  expect(habitLines(remembered())).toEqual([]);
});
it("lists what the person said and forgets one on request", async () => {
  const api = new Api(vi.fn());
  let preferences: Memory["preferences"] = [
    { term: "mushroom", kind: "dislike" },
    { term: "paneer", kind: "like" },
  ];
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (_path, method) => {
      if (method === "DELETE") preferences = preferences.slice(1);
      return remembered({ preferences });
    });
  render(createElement(MemoryPanel, { api }));
  expect(request).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Your food habits"));
  expect(await screen.findByText("Does not like mushroom")).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Forget mushroom"));
  await vi.waitFor(() =>
    expect(screen.queryByText("Does not like mushroom")).toBeNull(),
  );
  expect(screen.getByText("Likes paneer")).toBeTruthy();
  expect(request).toHaveBeenCalledWith("/preferences?term=mushroom", "DELETE");
});
it("explains an empty memory and reports a failed read", async () => {
  const api = new Api(vi.fn());
  vi.spyOn(api, "request")
    .mockResolvedValueOnce(remembered())
    .mockRejectedValueOnce(Error("offline"));
  render(createElement(MemoryPanel, { api }));
  fireEvent.click(screen.getByText("Your food habits"));
  expect(await screen.findByText(/^Nothing yet\./)).toBeTruthy();
  fireEvent.click(screen.getByText("Your food habits"));
  expect(await screen.findByRole("alert")).toBeTruthy();
});
