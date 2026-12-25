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
import { Composer } from "../src/features/chat/Composer";
import { useOrderSignals } from "../src/features/orders/signals";
import { reportOrders, reportTyping } from "../src/features/mascot";

vi.mock("../src/features/mascot", () => ({
  reportOrders: vi.fn(),
  reportTyping: vi.fn(),
}));
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

it("tells the mascot each time the person types in the chat field", () => {
  render(
    createElement(Composer, {
      send: () => {},
      disabled: false,
      starters: false,
    }),
  );
  const field = screen.getByLabelText("Message Genie");
  fireEvent.change(field, { target: { value: "p" } });
  fireEvent.change(field, { target: { value: "pa" } });
  expect(reportTyping).toHaveBeenCalledTimes(2);
});
it("passes the orders it reads on to the mascot", async () => {
  const api = new Api(vi.fn());
  const orders = [{ order_id: "o1", status: "PREPARING" }];
  vi.spyOn(api, "request").mockImplementation(async (path) =>
    path === "/orders" ? { orders } : { orders: [] },
  );
  function Probe() {
    useOrderSignals(api, 0);
    return null;
  }
  render(createElement(Probe));
  await waitFor(() => expect(reportOrders).toHaveBeenCalledWith(orders));
});
it("tells the mascot what is already there from its first read, then the feed's orders", async () => {
  const api = new Api(vi.fn());
  const listed = [{ order_id: "o1", status: "ACCEPTED" }];
  let arrive!: (page: unknown) => void;
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (path) =>
      path === "/orders"
        ? new Promise((resolve) => (arrive = resolve))
        : { orders: [] },
    );
  const orders = [{ order_id: "o1", status: "PREPARING" as const }];
  function Probe() {
    useOrderSignals(api, 0, orders);
    return null;
  }
  render(createElement(Probe));
  // A stream that opens sends its orders one by one: the list comes first.
  await waitFor(() => expect(request).toHaveBeenCalledTimes(2));
  expect(reportOrders).not.toHaveBeenCalled();
  arrive({ orders: listed });
  await waitFor(() => expect(reportOrders).toHaveBeenCalledTimes(2));
  expect(vi.mocked(reportOrders).mock.calls).toEqual([[listed], [orders]]);
  expect(request).toHaveBeenCalledTimes(2);
});
