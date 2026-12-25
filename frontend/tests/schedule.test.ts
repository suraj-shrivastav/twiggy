// @vitest-environment jsdom
import { createElement } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Orders } from "../src/features/orders/Orders";
import { ReviewCard } from "../src/features/checkout/ReviewCard";
import type {
  ProfileView,
  ReviewRequired,
} from "../src/lib/generated/contracts";
import historyPage from "../../backend/tests/commerce/fixtures/list_orders.json";
import detail from "../../backend/tests/commerce/fixtures/track_order.json";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";

const at = "2026-12-25T14:30:00Z"; // 8:00 pm in India.
const booked = {
  ...historyPage,
  next_cursor: null,
  orders: [
    {
      ...historyPage.orders[0],
      status: "SCHEDULED",
      placed_at: null,
      scheduled_for: at,
    },
  ],
};
function start() {
  const api = new Api(vi.fn());
  return { api, request: vi.spyOn(api, "request") };
}
// jsdom has no modal dialogs.
HTMLDialogElement.prototype.showModal ??= () => {};
HTMLDialogElement.prototype.close ??= () => {};
const NOW = new Date("2026-12-25T05:00:00Z");
function pick(...names: string[]) {
  for (const name of names)
    fireEvent.click(screen.getByRole("button", { name, exact: true } as never));
}
afterEach(() => {
  vi.useRealTimers();
  cleanup();
  vi.restoreAllMocks();
});
it("lists only bookings in the schedule, with the time each will be ordered", async () => {
  const { api, request } = start();
  request.mockResolvedValueOnce(booked);
  render(createElement(Orders, { api, initialId: "", scheduled: true }));
  expect(await screen.findByText(/Will be ordered .*25 Dec 2026/)).toBeTruthy();
  expect(request).toHaveBeenCalledWith("/orders?scheduled=true");
  expect(screen.getByText(/placed at its time only if nothing/i)).toBeTruthy();
});
it("says how to schedule when nothing is booked", async () => {
  const { api, request } = start();
  request.mockResolvedValueOnce({ orders: [], next_cursor: null });
  render(createElement(Orders, { api, initialId: "", scheduled: true }));
  expect(await screen.findByText(/Nothing is scheduled/)).toBeTruthy();
  expect(screen.getByText(/on the order review/)).toBeTruthy();
});
it("shows why a booking was not placed and offers only to cancel it", async () => {
  const { api, request } = start();
  request.mockResolvedValueOnce({
    order: {
      ...detail.order,
      status: "ACTION_REQUIRED",
      placed_at: null,
      scheduled_for: at,
      can_cancel: true,
    },
    events: [
      { status: "SCHEDULED", at: "2026-12-24T07:30:00Z", reason: null },
      { status: "ACTION_REQUIRED", at, reason: "price_changed" },
    ],
  });
  render(createElement(Orders, { api, initialId: "order-1", scheduled: true }));
  expect(await screen.findByText(/Not placed: the price changed/)).toBeTruthy();
  expect(screen.getByText(/Cancel it and order again/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Cancel order" }));
  expect(
    screen.getByRole("button", { name: /Confirm cancellation/ }),
  ).toBeTruthy();
});
function review(
  order_at: string | null,
  schedule?: (at: string | null) => void,
) {
  const r = {
    display_ref: "rv_1",
    step: "review",
    cart,
    address: {
      label: "Home",
      street: "12 Test Road",
      locality: "Kothrud",
      city: "Pune",
    },
    destination_label: "Home",
    expires_at: "2026-12-24T07:35:00Z",
    delivery_window: null,
    order_at,
  } as unknown as ReviewRequired;
  const profile = { diet: "nonveg", allergens: [] } as unknown as ProfileView;
  render(
    createElement(ReviewCard, {
      review: r,
      profile,
      disabled: false,
      approve: vi.fn(),
      decline: vi.fn(),
      edit: vi.fn(),
      schedule,
    }),
  );
}
it("states the booked time on the review and names the button for it", () => {
  review(at);
  expect(
    screen.getByText(/Will be ordered .*25 Dec 2026, 8:00:00 pm IST/),
  ).toBeTruthy();
  expect(
    screen.getByRole("button", { name: /^Schedule order · / }),
  ).toBeTruthy();
});
it("leaves an immediate review as it was", () => {
  review(null);
  expect(screen.queryByText(/Will be ordered/)).toBeNull();
  expect(
    screen.getByRole("button", { name: /^Confirm order · / }),
  ).toBeTruthy();
});
it("lets the person choose the order time in a dialog of the app", () => {
  vi.useFakeTimers({ now: NOW });
  const schedule = vi.fn();
  review(null, schedule);
  expect(screen.queryByRole("dialog", { hidden: true })).toBeNull();
  pick("Schedule");
  const set = screen.getByRole("button", { name: "Set time", hidden: true });
  expect((set as HTMLButtonElement).disabled).toBe(true);
  expect(document.querySelector("input[type=datetime-local]")).toBeNull();
  for (const name of ["Tomorrow", "8", "30", "PM"])
    fireEvent.click(screen.getByRole("button", { name, hidden: true }));
  fireEvent.click(set);
  const wanted = new Date(NOW);
  wanted.setDate(wanted.getDate() + 1);
  wanted.setHours(20, 30, 0, 0);
  expect(schedule).toHaveBeenCalledWith(wanted.toISOString());
  expect(
    screen.queryByRole("button", { name: "Order now instead", hidden: true }),
  ).toBeNull();
});
it("lets the person take the chosen time off again", () => {
  const schedule = vi.fn();
  review(at, schedule);
  pick("Change time");
  fireEvent.click(
    screen.getByRole("button", { name: "Order now instead", hidden: true }),
  );
  expect(schedule).toHaveBeenCalledWith(null);
});
it("shows no schedule button where scheduling is off", () => {
  review(null);
  expect(screen.queryByRole("button", { name: "Schedule" })).toBeNull();
});
it("sends no time that is already past", () => {
  vi.useFakeTimers({ now: NOW });
  const schedule = vi.fn();
  review(null, schedule);
  pick("Schedule");
  for (const name of ["Today", "12", "00", "AM"])
    fireEvent.click(screen.getByRole("button", { name, hidden: true }));
  fireEvent.click(
    screen.getByRole("button", { name: "Set time", hidden: true }),
  );
  expect(schedule).not.toHaveBeenCalled();
  expect(screen.getByRole("alert", { hidden: true }).textContent).toMatch(
    /within 7 days/,
  );
});
