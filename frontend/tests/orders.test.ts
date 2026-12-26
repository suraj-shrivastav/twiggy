// @vitest-environment jsdom
import { createElement } from "react";
import {
  act,
  cleanup,
  fireEvent,
  render,
  renderHook,
  screen,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api, Failure } from "../src/lib/api";
import { Orders } from "../src/features/orders/Orders";
import { useOrderFeed } from "../src/features/orders/useOrderFeed";
import type { Order } from "../src/lib/generated/contracts";
import { streams } from "./eventsource";
import historyPage from "../../backend/tests/commerce/fixtures/list_orders.json";
import detail from "../../backend/tests/commerce/fixtures/track_order.json";
import cancelled from "../../backend/tests/commerce/fixtures/cancel_order.json";

const eligible = {
  ...detail,
  order: { ...detail.order, status: "ACCEPTED", can_cancel: true },
};
function start() {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request");
  const show = (initialId = "") =>
    render(createElement(Orders, { api, initialId }));
  return { request, show };
}
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});
async function click(label: RegExp) {
  fireEvent.click(await screen.findByRole("button", { name: label }));
}
it("paginates and tracks only the explicitly selected order", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce({ ...historyPage, next_cursor: "a+b" })
    .mockResolvedValueOnce({
      ...historyPage,
      orders: [{ ...historyPage.orders[0], order_id: "other" }],
    })
    .mockResolvedValueOnce(detail);
  show();
  await click(/Older orders/);
  await screen.findByText("#other");
  expect(request).toHaveBeenCalledWith("/orders?cursor=a%2Bb");
  await click(/View order order-1/);
  expect(await screen.findByText(/Sample Dosa/)).toBeTruthy();
  expect(request).toHaveBeenLastCalledWith("/orders/order-1");
  expect(screen.queryByRole("button", { name: /Cancel order/ })).toBeNull();
});
it("withdraws cancellation after a preparation race and reports current status", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce(eligible)
    .mockRejectedValueOnce(
      new Failure(
        409,
        { code: "CANCELLATION_NOT_ALLOWED", message: "Too late" },
        "",
        null,
      ),
    )
    .mockResolvedValueOnce(detail);
  show("order-1");
  await click(/Cancel order/);
  expect(request).toHaveBeenCalledTimes(1);
  await click(/Confirm cancellation/);
  expect(await screen.findByText("Preparing")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Cancel order/ })).toBeNull();
  expect(screen.getByRole("alert").textContent).toMatch(/too late/i);
});
it("reconciles lost replies and retries only with the original key", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce(eligible)
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce(eligible)
    .mockResolvedValueOnce(cancelled);
  show("order-1");
  await click(/Cancel order/);
  await click(/Confirm cancellation/);
  await click(/Cancel order/);
  await click(/Confirm cancellation/);
  expect(await screen.findByText("Cancelled")).toBeTruthy();
  const writes = request.mock.calls.filter((call) => call[1] === "POST");
  expect(writes[0]).toEqual([
    "/orders/order-1/cancel",
    "POST",
    { idempotency_key: expect.any(String) },
  ]);
  expect(writes[1]).toEqual(writes[0]);
});
it("marks offline data stale and clears protected data on denied refresh", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce(eligible)
    .mockRejectedValueOnce(
      new Failure(404, { code: "NOT_FOUND", message: "private" }, "", null),
    );
  show("order-1");
  await screen.findByText(/Sample Dosa/);
  fireEvent(window, new Event("offline"));
  expect(screen.queryByRole("button", { name: /Cancel order/ })).toBeNull();
  expect(screen.getByRole("alert").textContent).toMatch(/offline/i);
  await act(async () => {
    fireEvent(window, new Event("online"));
  });
  expect(await screen.findByText(/unavailable/)).toBeTruthy();
  expect(screen.queryByText(/Sample Dosa/)).toBeNull();
});

it("does not claim the history is empty while a refresh is running", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce({ ...historyPage, orders: [], next_cursor: null })
    .mockReturnValueOnce(new Promise(() => {}));
  show();
  await screen.findByText("No orders yet.");
  await click(/Refresh orders/);
  expect(screen.getByRole("status")).toBeTruthy();
  expect(screen.queryByText("No orders yet.")).toBeNull();
});

it("shows the last history at once when reopened, while it is read again", async () => {
  const { request, show } = start();
  request
    .mockResolvedValueOnce({ ...historyPage, next_cursor: null })
    .mockReturnValueOnce(new Promise(() => {}));
  const first = show();
  const label = "View order " + historyPage.orders[0].order_id;
  await screen.findByRole("button", { name: label });
  first.unmount();
  show();
  expect(screen.getByRole("button", { name: label })).toBeTruthy();
  await screen.findByRole("status");
  expect(request).toHaveBeenCalledTimes(2);
});

const order = detail.order as unknown as Order;
// The same order some minutes on, in another status.
const later = (status: string, minutes: number) =>
  ({
    ...order,
    status,
    updated_at: new Date(
      Date.parse(order.updated_at) + minutes * 60_000,
    ).toISOString(),
  }) as Order;
const at = "2026-12-22T12:20:00Z";
function feed(enabled = true) {
  const opened = streams();
  const api = new Api(vi.fn());
  const { result, unmount } = renderHook(() => useOrderFeed(api, enabled));
  return { opened, api, unmount, now: () => result.current };
}

it("keeps the newest snapshot of each order that the stream sends", () => {
  const { opened, now } = feed();
  expect(opened.map((s) => s.url)).toEqual(["/api/orders/events"]);
  expect(now()).toMatchObject({ live: false });
  opened[0].open();
  expect(now()?.live).toBe(true);
  opened[0].send(order, at);
  opened[0].send({ ...order, order_id: "order-2" }, at);
  opened[0].send(later("OUT_FOR_DELIVERY", 9), "2026-12-22T12:29:00Z");
  expect(now()?.snapshots.size).toBe(2);
  expect(now()?.snapshots.get("order-1")).toEqual({
    order: later("OUT_FOR_DELIVERY", 9),
    verified_at: "2026-12-22T12:29:00Z",
  });
  // The snapshot of every five minutes: the same status, checked later.
  opened[0].send(later("OUT_FOR_DELIVERY", 9), "2026-12-22T12:34:00Z");
  expect(now()?.snapshots.get("order-1")?.verified_at).toBe(
    "2026-12-22T12:34:00Z",
  );
});
it("opens no stream while tracking is off", () => {
  const { opened, now } = feed(false);
  expect(opened).toHaveLength(0);
  expect(now()).toBeUndefined();
});
it("says when the stream has failed, tries it again, and says when it is back", () => {
  vi.useFakeTimers();
  const { opened, now } = feed();
  opened[0].open();
  opened[0].send(order, at);
  opened[0].fail();
  expect(now()?.live).toBe(false);
  expect(opened[0].closed).toBe(true);
  // What was known stays, to be shown as not live.
  expect(now()?.snapshots.get("order-1")?.verified_at).toBe(at);
  act(() => vi.advanceTimersByTime(5_000));
  expect(opened).toHaveLength(2);
  // A stream that cannot be opened is tried again too, after twice as long.
  opened[1].fail();
  act(() => vi.advanceTimersByTime(5_000));
  expect(opened).toHaveLength(2);
  act(() => vi.advanceTimersByTime(5_000));
  expect(opened).toHaveLength(3);
  expect(now()?.live).toBe(false);
  opened[2].open();
  expect(now()?.live).toBe(true);
});
it("tries a stream that keeps failing less and less often, and at once again after it opened", () => {
  vi.useFakeTimers();
  const { opened } = feed();
  // 5, 10, 20, 40 seconds, then every minute.
  for (let n = 0; n < 6; n++) {
    opened.at(-1)!.fail();
    act(() => vi.advanceTimersByTime(60_000));
  }
  expect(opened).toHaveLength(7);
  opened.at(-1)!.fail();
  act(() => vi.advanceTimersByTime(59_000));
  expect(opened).toHaveLength(7);
  act(() => vi.advanceTimersByTime(1_000));
  expect(opened).toHaveLength(8);
  opened.at(-1)!.open();
  opened.at(-1)!.fail();
  act(() => vi.advanceTimersByTime(5_000));
  expect(opened).toHaveLength(9);
});
it("closes the stream when the session ends, and does not open it again", () => {
  vi.useFakeTimers();
  const { opened, api } = feed();
  opened[0].open();
  api.close();
  expect(opened[0].closed).toBe(true);
  opened[0].fail();
  act(() => vi.advanceTimersByTime(60_000));
  expect(opened).toHaveLength(1);
});
it("closes the stream, and a retry that waits, when the page leaves", () => {
  vi.useFakeTimers();
  const { opened, unmount } = feed();
  opened[0].fail();
  unmount();
  act(() => vi.advanceTimersByTime(60_000));
  expect(opened).toHaveLength(1);
  const again = feed();
  again.unmount();
  expect(again.opened[0].closed).toBe(true);
});
it("takes an order's state that the page read another way, unless it is older", () => {
  const { opened, now } = feed();
  opened[0].open();
  opened[0].send(later("ACCEPTED", 3), at);
  act(() => now()?.take(later("OUT_FOR_DELIVERY", 9)));
  expect(now()?.snapshots.get("order-1")?.order.status).toBe(
    "OUT_FOR_DELIVERY",
  );
  // A reply that arrives late does not put the order back.
  act(() => now()?.take(later("PREPARING", 5)));
  expect(now()?.snapshots.get("order-1")?.order.status).toBe(
    "OUT_FOR_DELIVERY",
  );
});
