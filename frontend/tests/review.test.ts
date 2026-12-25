// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import {
  act,
  cleanup,
  fireEvent,
  render,
  renderHook,
  screen,
  waitFor,
} from "@testing-library/react";
import { add } from "../src/features/cart/state";
import { Api, Failure } from "../src/lib/api";
import { useCart } from "../src/features/cart/useCart";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";
import { ProfileForm } from "../src/features/account/ProfileForm";
import type { ProfileView } from "../src/lib/generated/contracts";
import Page from "../src/app/page";
import { AuthForm } from "../src/features/account/AuthForm";
import { TokenPanel } from "../src/features/account/TokenPanel";
import { CartPanel } from "../src/features/cart/CartPanel";
import type { Cart, GetMenuResult } from "../src/lib/generated/contracts";
import menu from "../../backend/tests/commerce/fixtures/get_menu.json";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  history.replaceState(null, "", "/");
});

it("clears the offline warning only when a current cart arrives", async () => {
  const api = new Api(vi.fn());
  vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  fireEvent(window, new Event("offline"));
  expect(result.current.error).toContain("Offline");
  fireEvent(window, new Event("online"));
  await waitFor(() => expect(result.current.stale).toBe(false));
  expect(result.current.error).toBe("");
});

const profile: ProfileView = {
  city: "Pune",
  diet: "veg",
  allergens: [],
  revision: 1,
  default_budget_paise: 50000,
  address: {
    city: "Pune",
    label: "Home",
    street: "Old street",
    locality: "Old locality",
    revision: 1,
    serviceable: true,
  },
};
it("does not submit an existing street under a different city", async () => {
  const api = new Api(vi.fn());
  const save = vi.spyOn(api, "request").mockResolvedValue(profile);
  render(createElement(ProfileForm, { api, profile, saved: vi.fn() }));
  fireEvent.change(screen.getByLabelText("City"), {
    target: { value: "Mumbai" },
  });
  expect(screen.queryByDisplayValue("Old street")).toBeNull();
  await act(async () => {
    fireEvent.click(screen.getByText("Save preferences"));
  });
  expect(save).toHaveBeenCalledWith(
    "/profile",
    "PUT",
    expect.objectContaining({ city: "Mumbai", address: null }),
  );
  fireEvent.click(screen.getByLabelText("Add delivery address"));
  expect(
    (screen.getByLabelText("Street address") as HTMLInputElement).value,
  ).toBe("");
});

const session = {
  authenticated: true,
  actor_id: "one",
  profile_complete: true,
  features: {},
  csrf_token: "nonce",
};
function mountPage() {
  vi.spyOn(Api.prototype, "session").mockResolvedValue(session);
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile" ? profile : cart,
  );
  render(createElement(Page));
}
it("exits reset even when a normal session opens the recovery URL", async () => {
  history.replaceState(null, "", "/?auth=reset&keep=1");
  mountPage();
  fireEvent.click(await screen.findByRole("button", { name: "Cancel reset" }));
  expect(location.search).toBe("?keep=1");
  expect(await screen.findByLabelText("Message Genie")).toBeTruthy();
});

it.each([401, 403])(
  "keeps the client and email on login failure %i",
  async (status) => {
    const expired = vi.fn();
    const api = new Api(expired);
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(Response.json(session))
        .mockResolvedValueOnce(
          Response.json(
            {
              error: {
                code: status === 401 ? "UNAUTHENTICATED" : "CSRF_FAILED",
                message: "Denied",
              },
            },
            { status },
          ),
        ),
    );
    await api.session();
    render(
      createElement(AuthForm, {
        api,
        reset: false,
        notice: "",
        reload: vi.fn(),
      }),
    );
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "user@example.invalid" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "invalid-example" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const alert = await screen.findByRole("alert");
    expect(expired).not.toHaveBeenCalled();
    expect(api.signal.aborted).toBe(false);
    expect(screen.getByDisplayValue("user@example.invalid")).toBeTruthy();
    expect(alert.textContent).toMatch(status === 401 ? /sign in/i : /Denied/);
  },
);

it("preserves typed filters through a failed tab check and clears the warning after recovery", async () => {
  // jsdom has no modal dialogs.
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  mountPage();
  fireEvent.click(await screen.findByRole("button", { name: "Menus" }));
  const cuisine = await screen.findByLabelText("Cuisine");
  fireEvent.change(cuisine, { target: { value: "Italian" } });
  vi.mocked(Api.prototype.session).mockRejectedValueOnce(
    new Error("Unavailable"),
  );
  await act(async () => {
    fireEvent(window, new Event("pageshow"));
  });
  expect(screen.queryByDisplayValue("Italian")).toBe(cuisine);
  expect(screen.getByText(/could not verify your session/i)).toBeTruthy();
  await act(async () => {
    fireEvent(window, new Event("online"));
  });
  expect(screen.queryByText(/could not verify your session/i)).toBeNull();
});

it("reveals only a newly issued token, copies on demand and forgets it on dismissal", async () => {
  const api = new Api(vi.fn());
  const secret = crypto.randomUUID();
  const store = vi.fn();
  vi.stubGlobal("localStorage", { setItem: store });
  vi.stubGlobal("sessionStorage", { setItem: store });
  const copy = vi.fn().mockResolvedValue(undefined);
  vi.stubGlobal("navigator", { clipboard: { writeText: copy } });
  const request = vi
    .spyOn(api, "request")
    .mockImplementation(async (path, method) => {
      if (method === "POST")
        return {
          token: secret,
          id: "external",
          expires_at: "2027-01-01T00:00:00Z",
        };
      return { tokens: [] };
    });
  render(createElement(TokenPanel, { api }));
  await act(async () => {
    fireEvent.click(screen.getByText("View external access"));
  });
  await act(async () => {
    fireEvent.click(screen.getByText("Issue MCP token"));
  });
  expect(request).toHaveBeenCalledWith("/mcp-tokens", "POST", {});
  expect(screen.getByText(secret)).toBeTruthy();
  expect(copy).not.toHaveBeenCalled();
  await act(async () => {
    fireEvent.click(screen.getByText("Copy token"));
  });
  expect(copy).toHaveBeenCalledWith(secret);
  await act(async () => {
    fireEvent.click(screen.getByText("Dismiss token"));
  });
  expect(screen.queryByText(secret)).toBeNull();
  expect(screen.queryByText("Copy token")).toBeNull();
  expect(store).not.toHaveBeenCalled();
});

it("handles copy denial and revokes by id without revealing a token again", async () => {
  const api = new Api(vi.fn());
  const copy = vi.fn().mockRejectedValue(new Error("denied"));
  vi.stubGlobal("navigator", { clipboard: { writeText: copy } });
  const meta = {
    id: "example",
    expires_at: "2027-01-01T00:00:00Z",
    revoked_at: null,
  };
  const request = vi
    .spyOn(api, "request")
    .mockResolvedValueOnce({ tokens: [] })
    .mockResolvedValueOnce({ ...meta, token: "sample-only" })
    .mockResolvedValueOnce({ tokens: [meta] })
    .mockResolvedValueOnce({ ...meta, revoked_at: "2026-12-23" })
    .mockResolvedValueOnce({ tokens: [{ ...meta, revoked_at: "2026-12-23" }] });
  render(createElement(TokenPanel, { api }));
  for (const label of [
    "View external access",
    "Issue MCP token",
    "Copy token",
  ]) {
    await act(async () => {
      fireEvent.click(screen.getByText(label));
    });
  }
  expect(screen.getByText(/copy it manually/)).toBeTruthy();
  await act(async () => {
    fireEvent.click(screen.getByText("Dismiss token"));
  });
  await act(async () => {
    fireEvent.click(screen.getByText("Revoke"));
  });
  expect(request).toHaveBeenCalledWith("/mcp-tokens/example", "DELETE");
  expect(screen.getByText("Revoked")).toBeTruthy();
  expect(screen.queryByText("sample-only")).toBeNull();
});

it("offers an eligible swap on the restricted line and leaves the other line alone", async () => {
  const api = new Api(vi.fn());
  const first = cart.items[0];
  const next = { ...first, dish_id: "second", name: "Plain rice" };
  const blocked: Cart = {
    ...cart,
    constraints: { excluded_allergens: ["dairy"] },
    blockers: ["ALLERGEN_BLOCKED"],
    items: [first, next],
  };
  const base = menu.dishes[0];
  const result: GetMenuResult = {
    ...menu,
    restaurant: { ...menu.restaurant, city: "Pune" },
    dishes: [
      {
        ...base,
        allergens: ["dairy"],
        availability: "RESTRICTED",
        veg_type: "veg",
      },
      {
        ...base,
        dish_id: "second",
        name: "Plain rice",
        allergens: [],
        availability: "AVAILABLE",
        veg_type: "veg",
      },
    ],
  };
  vi.spyOn(api, "request").mockResolvedValue(result);
  const swap = vi.fn();
  const props = {
    api,
    cart: blocked,
    profile,
    write: vi.fn(),
    disabled: false,
    swap,
    clearSwap: vi.fn(),
  };
  render(createElement(CartPanel, props));
  const label = await screen.findByText(/Sample Dosa is restricted/);
  expect(label).toBeTruthy();
  expect(screen.queryByText(/Plain rice is restricted/)).toBeNull();
  fireEvent.click(screen.getByText(/Try Plain rice/));
  expect(swap).toHaveBeenCalledWith(
    first.dish_id,
    result.restaurant,
    result.dishes[1],
  );
});

it("removes the reset parameter after a rejected reset without looping", async () => {
  history.replaceState(null, "", "/?auth=reset&keep=1");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string) => {
      if (path === "/api/auth/reset") {
        return Response.json(
          { error: { code: "UNAUTHENTICATED", message: "Denied" } },
          { status: 401 },
        );
      }
      if (path === "/api/session") return Response.json(session);
      if (path === "/api/profile") return Response.json(profile);
      return Response.json(cart);
    }),
  );
  render(createElement(Page));
  fireEvent.change(await screen.findByLabelText("New password"), {
    target: { value: "example-only" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Set new password" }));
  expect(await screen.findByLabelText("Message Genie")).toBeTruthy();
  expect(location.search).toBe("?keep=1");
  expect(screen.queryByLabelText("New password")).toBeNull();
  expect(screen.queryByText(/your session expired/i)).toBeNull();
  expect(screen.getByText(/password was not changed/i)).toBeTruthy();
});

it("retains the failed write message after the follow-up cart refresh", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  request.mockRejectedValueOnce(
    new Failure(
      412,
      { code: "CART_CONFLICT", message: "Cart changed" },
      "",
      null,
    ),
  );
  await act(async () => {
    await result.current.write(add(result.current.cart!, "D0001"));
  });
  expect(result.current.stale).toBe(false);
  expect(result.current.error).toBe("Cart changed");
});

it("uses the cart a write returns, without reading it again", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  const next = { ...cart, cart_version: cart.cart_version + 1 };
  request.mockResolvedValueOnce(next);
  await act(async () => {
    await result.current.write(add(result.current.cart!, "D0001"));
  });
  expect(result.current.cart).toEqual(next);
  expect(result.current.status).toBe("Cart updated.");
  expect(result.current.disabled).toBe(false);
  expect(request.mock.calls.map((c) => c[1] ?? "GET")).toEqual(["GET", "POST"]);
});

it("reads the cart again after an uncertain write and after its repeat", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  request.mockRejectedValueOnce(new TypeError("Failed to fetch"));
  await act(async () => {
    await result.current.write(add(result.current.cart!, "D0001"));
  });
  expect(request.mock.calls.map((c) => c[1] ?? "GET")).toEqual([
    "GET",
    "POST",
    "GET",
  ]);
  expect(result.current.retry).toBeTruthy();
  await act(async () => {
    await result.current.write(result.current.retry!);
  });
  expect(request.mock.calls.map((c) => c[1] ?? "GET")).toEqual([
    "GET",
    "POST",
    "GET",
    "POST",
    "GET",
  ]);
  expect(result.current.retry).toBeUndefined();
});

it("ignores a returned cart older than the one held and reads it again", async () => {
  const api = new Api(vi.fn());
  const held = { ...cart, cart_version: 5 };
  const request = vi.spyOn(api, "request").mockResolvedValue(held);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  request.mockResolvedValueOnce({ ...held, cart_version: 4 });
  await act(async () => {
    await result.current.write(add(result.current.cart!, "D0001"));
  });
  expect(request).toHaveBeenCalledTimes(3);
  expect(result.current.cart).toEqual(held);
});

it("applies a cart sent by the server and fences an older one", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  const next = { ...cart, cart_version: cart.cart_version + 1 } as Cart;
  act(() => {
    expect(result.current.apply(next)).toBe(next);
  });
  expect(result.current.cart).toBe(next);
  act(() => {
    expect(result.current.apply(cart as Cart)).toBeUndefined();
  });
  expect(result.current.cart).toBe(next);
  expect(request).toHaveBeenCalledTimes(1);
});

it("answers the events of one tab return with one background read", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  let arrive!: (c: Cart) => void;
  request.mockReturnValueOnce(new Promise((resolve) => (arrive = resolve)));
  act(() => {
    fireEvent(document, new Event("visibilitychange"));
    fireEvent(window, new Event("pageshow"));
  });
  expect(request).toHaveBeenCalledTimes(2);
  expect(result.current.disabled).toBe(false);
  await act(async () => arrive({ ...cart, cart_version: 9 } as Cart));
  expect(result.current.cart?.cart_version).toBe(9);
});

it("starts the profile and the cart together, after the session", async () => {
  const order: string[] = [];
  let sessionDone = false;
  vi.spyOn(Api.prototype, "session").mockImplementation(async () => {
    order.push("/session");
    await Promise.resolve();
    sessionDone = true;
    return session;
  });
  let profileArrives!: (p: ProfileView) => void;
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) => {
    expect(sessionDone).toBe(true);
    order.push(path);
    if (path === "/profile")
      return new Promise((resolve) => (profileArrives = resolve));
    return cart;
  });
  render(createElement(Page));
  await waitFor(() => expect(order).toEqual(["/session", "/cart", "/profile"]));
  await act(async () => profileArrives(profile));
  expect(await screen.findByLabelText("Message Genie")).toBeTruthy();
  await waitFor(() => expect(screen.getByText(/Order cap/)).toBeTruthy());
  expect(order.filter((p) => p === "/cart")).toHaveLength(1);
});

it("saves preferences in place and reads only the cart again", async () => {
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  mountPage();
  const session = vi.mocked(Api.prototype.session);
  const request = vi.mocked(Api.prototype.request);
  fireEvent.click(await screen.findByRole("button", { name: /^Profile/ }));
  await screen.findByText("Save preferences");
  session.mockClear();
  request.mockClear();
  request.mockImplementation(async (path, method) =>
    path === "/profile" && method === "PUT"
      ? { ...profile, revision: 2, city: "Mumbai", address: null }
      : path === "/profile"
        ? profile
        : cart,
  );
  await act(async () => {
    fireEvent.click(screen.getByText("Save preferences"));
  });
  expect(await screen.findByText("Preferences saved.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Profile, Mumbai" })).toBeTruthy();
  expect(screen.queryByText("Save preferences")).toBeNull();
  expect(session).not.toHaveBeenCalled();
  expect(
    request.mock.calls
      .map((c) => (c[1] ?? "GET") + " " + c[0])
      // The navbar's order marks are read on their own clock.
      .filter((c) => !c.includes("/menu") && !c.includes("/orders")),
  ).toEqual(["PUT /profile", "GET /cart"]);
});

it("starts a schedule from the schedules dialog: the chat with an empty cart", async () => {
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  vi.spyOn(Api.prototype, "session").mockResolvedValue(session);
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile"
      ? profile
      : String(path).startsWith("/orders")
        ? { orders: [], next_cursor: null }
        : { ...cart, items: [] },
  );
  render(createElement(Page));
  fireEvent.click(await screen.findByRole("button", { name: "Schedules" }));
  expect(await screen.findByText(/Nothing is scheduled/)).toBeTruthy();
  expect(
    screen.queryByRole("button", { name: /Refresh/, hidden: true }),
  ).toBeNull();
  fireEvent.click(
    screen.getByRole("button", { name: "Schedule an order", hidden: true }),
  );
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByLabelText("Message Genie")),
  );
  expect(screen.queryByText(/Nothing is scheduled/)).toBeNull();
});
