// @vitest-environment jsdom
import { createElement } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Results } from "../src/features/catalogue/Results";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";

afterEach(cleanup);
it("finds a dish by its name, not only by cuisine", async () => {
  const api = new Api(vi.fn());
  const request = vi
    .spyOn(api, "request")
    .mockResolvedValue({ restaurants: [], next_cursor: null });
  const props = {
    api,
    cart,
    profile: { city: "Pune", diet: "veg", allergens: [] },
  };
  render(createElement(Results, props as never));
  fireEvent.change(screen.getByLabelText("Dish"), {
    target: { value: "Bhel Puri" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Find dishes" }));
  await screen.findByText(/No matches/);
  const asked = new URLSearchParams(
    String(request.mock.calls[0][0]).split("?")[1],
  );
  expect(asked.get("dish_name")).toBe("Bhel Puri");
  expect(asked.has("cuisine")).toBe(false);
});
