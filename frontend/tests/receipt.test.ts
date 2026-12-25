// @vitest-environment jsdom
import { createElement } from "react";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Receipt } from "../src/features/checkout/ReviewCard";
import { useOrderSignals } from "../src/features/orders/signals";
import type { Order } from "../src/lib/generated/contracts";
import detail from "../../backend/tests/commerce/fixtures/track_order.json";

const placed = { ...detail.order, status: "PLACED" } as unknown as Order;
afterEach(cleanup);
it("says the order is placed with its dishes, arrival time and cost", () => {
  const track = vi.fn();
  render(createElement(Receipt, { order: placed, name: "Dosa House", track }));
  expect(screen.getByRole("heading", { name: "Order placed" })).toBeTruthy();
  expect(screen.getByText(/2 × Sample Dosa/)).toBeTruthy();
  expect(screen.getByText(/Dosa House/)).toBeTruthy();
  expect(screen.getByText(/Arriving 6:05 pm – 6:15 pm/)).toBeTruthy();
  expect(screen.getByText("₹400")).toBeTruthy();
  expect(screen.getByText("Simulated · no payment taken")).toBeTruthy();
  expect(screen.queryByText(/order-1/)).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Track order" }));
  expect(track).toHaveBeenCalledWith("order-1");
});
it("says when a scheduled order will be placed", () => {
  const order = {
    ...placed,
    status: "SCHEDULED",
    placed_at: null,
    scheduled_for: "2026-12-25T14:30:00Z",
  } as unknown as Order;
  render(createElement(Receipt, { order, track: vi.fn() }));
  expect(screen.getByRole("heading", { name: "Order scheduled" })).toBeTruthy();
  expect(
    screen.getByText(/Will be ordered 25 Dec 2026, 8:00:00 pm IST/),
  ).toBeTruthy();
});
it("counts the orders on their way and the bookings that wait", async () => {
  const api = new Api(vi.fn());
  const of = (...status: string[]) => ({
    orders: status.map((s, n) => ({ order_id: String(n), status: s })),
    next_cursor: null,
  });
  vi.spyOn(api, "request").mockImplementation(async (path) =>
    path === "/orders"
      ? of(
          "PREPARING",
          "DELIVERED",
          "OUT_FOR_DELIVERY",
          "CANCELLED",
          "SCHEDULED",
        )
      : of("SCHEDULED", "ACTION_REQUIRED"),
  );
  function Probe() {
    const { arriving, booked } = useOrderSignals(api, 0);
    return createElement("p", null, `${arriving} arriving, ${booked} booked`);
  }
  render(createElement(Probe));
  await waitFor(() =>
    expect(screen.getByText("2 arriving, 1 booked")).toBeTruthy(),
  );
});
