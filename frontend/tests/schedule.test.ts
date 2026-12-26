// @vitest-environment jsdom
import { createElement } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { inr } from "../src/lib/money";
import { Orders } from "../src/features/orders/Orders";
import { Checkout } from "../src/features/checkout/Checkout";
import type { Cart, ReviewRequired } from "../src/lib/generated/contracts";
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
  expect(screen.getByText(/on the order review in your cart/)).toBeTruthy();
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
function review(order_at: string | null, scheduling = false, over = {}) {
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
    ...over,
  } as unknown as ReviewRequired;
  const actions = {
    open: vi.fn(),
    approve: vi.fn(),
    decline: vi.fn(),
    schedule: vi.fn(),
  };
  render(
    createElement(Checkout, {
      review: r,
      cart: cart as Cart,
      actions,
      disabled: false,
      scheduling,
    }),
  );
  return actions;
}
it("shows where, when and how much, and leaves the dishes to the cart", () => {
  const actions = review(null, false, {
    delivery_window: {
      start: "2026-12-24T12:35:00Z",
      end: "2026-12-24T12:45:00Z",
    },
  });
  const section = screen.getByRole("region", { name: "Order review" });
  expect(screen.getByRole("heading", { name: "Review order" })).toBeTruthy();
  expect(section.textContent).toContain("Expires 1:05 pm");
  expect(
    screen.getByText("Simulated order · No payment required"),
  ).toBeTruthy();
  expect(section.textContent).toContain("Deliver to Home");
  expect(screen.getByText("12 Test Road, Kothrud, Pune")).toBeTruthy();
  expect(section.textContent).toContain(
    cart.eta_minutes + " min estimate · Arriving 24 Dec, 6:05 pm – 6:15 pm",
  );
  expect(section.textContent).toContain("Total" + inr(cart.total_paise));
  expect(section.textContent).not.toContain(cart.items[0].name);
  expect(section.textContent).not.toContain("Your requirements");
  expect(screen.queryByRole("button", { name: "Edit cart" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: /^Confirm order · / }));
  expect(actions.approve).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: "Decline" }));
  expect(actions.decline).toHaveBeenCalledOnce();
});
it("brings itself into view when it opens, so its buttons can be reached", () => {
  // Chromium answers with a promise, which an effect must not hand to React.
  const into = vi.fn(async () => {});
  Element.prototype.scrollIntoView = into;
  const failed = vi.spyOn(console, "error").mockImplementation(() => {});
  review(null);
  expect(into).toHaveBeenCalledOnce();
  expect(into.mock.contexts[0]).toBe(
    screen.getByRole("region", { name: "Order review" }),
  );
  expect(cleanup).not.toThrow();
  expect(failed).not.toHaveBeenCalled();
});
it("asks a second time above ₹2,000, with no change of time", () => {
  review(null, true, { step: "high_value" });
  expect(
    screen.getByRole("heading", {
      name: "Confirm " + inr(cart.total_paise) + " again",
    }),
  ).toBeTruthy();
  expect(screen.getByRole("status").textContent).toMatch(/exceeds ₹2,000/);
  expect(
    screen.getByRole("button", { name: /^Confirm again · / }),
  ).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Schedule" })).toBeNull();
});
it("states the booked time on the review and names the button for it", () => {
  review(at);
  expect(screen.getByText("Will be ordered 25 Dec, 8:00 pm")).toBeTruthy();
  expect(
    screen.getByRole("button", { name: /^Schedule order · / }),
  ).toBeTruthy();
});
it("says an immediate order is placed now, in the same line", () => {
  review(null);
  expect(screen.queryByText(/Will be ordered/)).toBeNull();
  expect(screen.getByText("Ordered as soon as you confirm")).toBeTruthy();
  expect(
    screen.getByRole("button", { name: /^Confirm order · / }),
  ).toBeTruthy();
});
it("keeps one name on the schedule button, with or without a time", () => {
  review(at, true);
  expect(screen.getByRole("button", { name: "Schedule" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Change time" })).toBeNull();
});
const hidden = (name: string) =>
  screen.getByRole("button", { name, hidden: true }) as HTMLButtonElement;
const times = () =>
  screen.getByRole("combobox", {
    name: "Time",
    hidden: true,
  }) as HTMLSelectElement;
// The label of a day of the calendar, as many days after NOW.
function dayAfter(n: number) {
  const d = new Date(NOW);
  d.setDate(d.getDate() + n);
  return d.toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}
function timeAfter(n: number, hour: number, minute: number) {
  const d = new Date(NOW);
  d.setDate(d.getDate() + n);
  d.setHours(hour, minute, 0, 0);
  return d.toISOString();
}
it("lets the person choose a day on a calendar and a time from a list", () => {
  vi.useFakeTimers({ now: NOW });
  const { schedule } = review(null, true);
  expect(screen.queryByRole("dialog", { hidden: true })).toBeNull();
  pick("Schedule");
  expect(hidden("Set time").disabled).toBe(true);
  expect(document.querySelector("input[type=datetime-local]")).toBeNull();
  fireEvent.click(hidden(dayAfter(1)));
  expect(hidden(dayAfter(1)).getAttribute("aria-pressed")).toBe("true");
  fireEvent.change(times(), { target: { value: timeAfter(1, 20, 30) } });
  fireEvent.click(hidden("Set time"));
  expect(schedule).toHaveBeenCalledWith(timeAfter(1, 20, 30));
  expect(
    screen.queryByRole("button", { name: "Order now instead", hidden: true }),
  ).toBeNull();
});
it("offers only the days and times the server takes", () => {
  vi.useFakeTimers({ now: NOW });
  review(null, true);
  pick("Schedule");
  expect(hidden(dayAfter(0)).disabled).toBe(false);
  expect(hidden(dayAfter(7)).disabled).toBe(false);
  expect(hidden(dayAfter(-1)).disabled).toBe(true);
  expect(hidden(dayAfter(8)).disabled).toBe(true);
  const offered = () =>
    [...times().options].map((o) => o.value).filter(Boolean);
  for (const n of [0, 7]) {
    fireEvent.click(hidden(dayAfter(n)));
    expect(offered().length).toBeGreaterThan(0);
    for (const value of offered()) {
      const ahead = Date.parse(value) - NOW.getTime();
      expect(ahead).toBeGreaterThanOrEqual(60_000);
      expect(ahead).toBeLessThanOrEqual(7 * 86_400_000);
    }
  }
});
it("lets the person take the chosen time off again", () => {
  const { schedule } = review(at, true);
  pick("Schedule");
  fireEvent.click(
    screen.getByRole("button", { name: "Order now instead", hidden: true }),
  );
  expect(schedule).toHaveBeenCalledWith(null);
});
it("shows no schedule button where scheduling is off", () => {
  review(null);
  expect(screen.queryByRole("button", { name: "Schedule" })).toBeNull();
});
it("sends no time that passed while the dialog was open", () => {
  vi.useFakeTimers({ now: NOW });
  const { schedule } = review(null, true);
  pick("Schedule");
  fireEvent.click(hidden(dayAfter(0)));
  const first = times().options[1].value;
  fireEvent.change(times(), { target: { value: first } });
  vi.setSystemTime(Date.parse(first));
  fireEvent.click(hidden("Set time"));
  expect(schedule).not.toHaveBeenCalled();
  expect(screen.getByRole("alert", { hidden: true }).textContent).toMatch(
    /within 7 days/,
  );
});
