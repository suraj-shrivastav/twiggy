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
