// @vitest-environment jsdom
import { createElement } from "react";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Api, Failure } from "../src/lib/api";
import { Orders } from "../src/features/orders/Orders";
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
  await screen.findByText("other");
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
