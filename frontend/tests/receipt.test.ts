// @vitest-environment jsdom
import { createElement } from "react";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { Receipt } from "../src/features/checkout/Receipt";
import { EVERY, useOrderSignals } from "../src/features/orders/signals";
import type { OrderFeed } from "../src/features/orders/useOrderFeed";
import type { Order } from "../src/lib/generated/contracts";
import detail from "../../backend/tests/commerce/fixtures/track_order.json";

const placed = { ...detail.order, status: "PLACED" } as unknown as Order;
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
});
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

const at = "2026-12-22T12:20:00Z"; // 5:50 pm in India.
const feed = (status: string, live = true): OrderFeed => ({
  snapshots: new Map([
    [
      placed.order_id,
      { order: { ...placed, status } as Order, verified_at: at },
    ],
  ]),
  live,
  take: vi.fn(),
});
it.each([
  ["ACCEPTED", "Accepted"],
  ["PREPARING", "Preparing"],
  ["OUT_FOR_DELIVERY", "Out for delivery"],
  ["DELIVERED", "Delivered"],
])(
  "shows the feed's newest state of its order, %s, and when it was checked",
  (status, label) => {
    render(
      createElement(Receipt, {
        order: placed,
        track: vi.fn(),
        feed: feed(status),
      }),
    );
    expect(screen.getByRole("heading", { name: label })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Order placed" })).toBeNull();
    expect(screen.getByText("Checked 5:50 pm")).toBeTruthy();
  },
);
it("no longer says that a delivered order is arriving", () => {
  render(
    createElement(Receipt, {
      order: placed,
      track: vi.fn(),
      feed: feed("DELIVERED"),
    }),
  );
  expect(screen.queryByText(/Arriving/)).toBeNull();
});
it("says in words that a card is not live, with the time it was last checked", () => {
  render(
    createElement(Receipt, {
      order: placed,
      track: vi.fn(),
      feed: feed("PREPARING", false),
    }),
  );
  expect(screen.getByRole("heading", { name: "Preparing" })).toBeTruthy();
  expect(screen.getByText("Not live · checked 5:50 pm")).toBeTruthy();
});
it("shows the order as it was given while the feed has nothing of it", () => {
  const other = { ...feed("DELIVERED"), snapshots: new Map() };
  render(
    createElement(Receipt, { order: placed, track: vi.fn(), feed: other }),
  );
  expect(screen.getByRole("heading", { name: "Order placed" })).toBeTruthy();
  expect(screen.queryByText(/checked/i)).toBeNull();
});

const statuses = (...status: string[]) =>
  status.map((s, n) => ({ order_id: String(n), status: s })) as Order[];
function Marks({ api, orders }: { api: Api; orders?: Order[] }) {
  const { arriving, booked } = useOrderSignals(api, 0, orders);
  return createElement("p", null, `${arriving} arriving, ${booked} booked`);
}
const lists = (path: unknown) =>
  String(path).split("?")[0] === "/orders" ? { orders: [] } : undefined;
it("takes the navbar's marks from the feed's orders after its first read, and reads no more", async () => {
  vi.useFakeTimers();
  const api = new Api(vi.fn());
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (p) => lists(p));
  const orders = statuses("ACCEPTED", "SCHEDULED", "DELIVERED", "CANCELLED");
  render(createElement(Marks, { api, orders }));
  await act(async () => {});
  expect(screen.getByText("1 arriving, 1 booked")).toBeTruthy();
  expect(request).toHaveBeenCalledTimes(2);
  await act(async () => vi.advanceTimersByTime(60_000));
  expect(request).toHaveBeenCalledTimes(2);
});
it("leaves the orders unread while the tab is hidden, and reads once when it is seen again", async () => {
  vi.useFakeTimers();
  const api = new Api(vi.fn());
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (p) => lists(p));
  let hidden = false;
  vi.spyOn(document, "hidden", "get").mockImplementation(() => hidden);
  const turn = (to: boolean) =>
    act(async () => {
      hidden = to;
      fireEvent(document, new Event("visibilitychange"));
    });
  render(createElement(Marks, { api }));
  await act(async () => {});
  // One read asks for the orders and for the bookings.
  expect(request).toHaveBeenCalledTimes(2);
  await turn(true);
  await act(async () => vi.advanceTimersByTime(3 * EVERY));
  expect(request).toHaveBeenCalledTimes(2);
  await turn(false);
  expect(request).toHaveBeenCalledTimes(4);
  // Nothing came due while it was hidden this time.
  await turn(true);
  await turn(false);
  expect(request).toHaveBeenCalledTimes(4);
  await act(async () => vi.advanceTimersByTime(EVERY));
  expect(request).toHaveBeenCalledTimes(6);
});
it("reads the orders itself while the feed is away, and stops when it is back", async () => {
  vi.useFakeTimers();
  const api = new Api(vi.fn());
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (p) => lists(p));
  const orders = statuses("ACCEPTED", "SCHEDULED");
  const page = (fed?: Order[]) => createElement(Marks, { api, orders: fed });
  const { rerender } = render(page(orders));
  await act(async () => {});
  expect(screen.getByText("1 arriving, 1 booked")).toBeTruthy();
  let arrive!: (page: unknown) => void;
  request.mockClear();
  request.mockImplementation(async (path) =>
    path === "/orders"
      ? new Promise((resolve) => (arrive = resolve))
      : lists(path),
  );
  rerender(page());
  await act(async () => {});
  // The read is on its way: the feed's marks stay until it answers.
  expect(request).toHaveBeenCalledWith("/orders");
  expect(screen.getByText("1 arriving, 1 booked")).toBeTruthy();
  await act(async () => arrive({ orders: statuses("PREPARING", "PLACED") }));
  expect(screen.getByText("2 arriving, 0 booked")).toBeTruthy();
  await act(async () => vi.advanceTimersByTime(30_000));
  expect(request.mock.calls.filter(([p]) => p === "/orders")).toHaveLength(2);
  rerender(page(statuses("OUT_FOR_DELIVERY")));
  expect(screen.getByText("1 arriving, 0 booked")).toBeTruthy();
  request.mockClear();
  await act(async () => vi.advanceTimersByTime(60_000));
  expect(request).not.toHaveBeenCalled();
});
