// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, waitFor } from "@testing-library/react";
import type { Cart } from "../src/lib/generated/contracts";

const props = {
  cart: { cart_id: "c1", cart_version: 1, items: [] } as unknown as Cart,
  history: [],
  busy: false,
  approval: false,
  trouble: false,
  offline: false,
};
async function load(flag: string | undefined, dock?: () => unknown) {
  vi.resetModules();
  if (flag === undefined) vi.unstubAllEnvs();
  else vi.stubEnv("NEXT_PUBLIC_FEATURE_MASCOT", flag);
  const loaded = vi.fn();
  vi.doMock("../src/features/mascot/ui/Dock", () => {
    loaded();
    return {
      default: dock ?? (() => createElement("div", { "data-testid": "miso" })),
    };
  });
  const mind = vi.fn();
  vi.doMock("../src/features/mascot/application/mind", () => {
    mind();
    return { orderSeen: vi.fn() };
  });
  return { ...(await import("../src/features/mascot")), loaded, mind };
}
afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.doUnmock("../src/features/mascot/ui/Dock");
  vi.doUnmock("../src/features/mascot/application/mind");
});

it("is off by default and runs no mascot code", async () => {
  for (const flag of [undefined, "", "0", "false"]) {
    const { MascotDock, mascotEnabled, reportOrder, loaded, mind } =
      await load(flag);
    expect(mascotEnabled, String(flag)).toBe(false);
    const { container } = render(createElement(MascotDock, props));
    reportOrder({ order_id: "o1", status: "DELIVERED" } as never);
    await new Promise((r) => setTimeout(r, 20));
    expect(container.innerHTML).toBe("");
    expect(loaded).not.toHaveBeenCalled();
    expect(mind).not.toHaveBeenCalled();
    cleanup();
  }
});
it("mounts the mascot when the flag is on", async () => {
  const { MascotDock, mascotEnabled, loaded } = await load("1");
  expect(mascotEnabled).toBe(true);
  const { findByTestId } = render(createElement(MascotDock, props));
  expect(await findByTestId("miso")).toBeTruthy();
  expect(loaded).toHaveBeenCalled();
});
it("contains a mascot failure so the page around it keeps working", async () => {
  const quiet = vi.spyOn(console, "error").mockImplementation(() => {});
  const { MascotDock, loaded } = await load("true", () => {
    throw Error("broken mascot");
  });
  const { container, getByText } = render(
    createElement(
      "div",
      null,
      createElement("button", null, "Review order"),
      createElement(MascotDock, props),
    ),
  );
  await waitFor(() => expect(loaded).toHaveBeenCalled());
  await waitFor(() => expect(quiet).toHaveBeenCalled());
  expect(getByText("Review order")).toBeTruthy();
  expect(container.querySelector("[data-testid=miso]")).toBeNull();
  quiet.mockRestore();
});
