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
  within,
} from "@testing-library/react";
import { add, edit } from "../src/features/cart/state";
import { Api, Failure } from "../src/lib/api";
import { useCart } from "../src/features/cart/useCart";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";
import { ProfileForm } from "../src/features/account/ProfileForm";
import type { ProfileView } from "../src/lib/generated/contracts";
import Page from "../src/app/page";
import { AuthForm } from "../src/features/account/AuthForm";
import { TokenPanel } from "../src/features/account/TokenPanel";
import { CartPanel } from "../src/features/cart/CartPanel";
import type {
  Cart,
  GetMenuResult,
  ReviewRequired,
  TurnRequest,
} from "../src/lib/generated/contracts";
import { CloseCart } from "../src/components/Shell";
import type { CheckoutState } from "../src/features/checkout/useCheckout";
import menu from "../../backend/tests/commerce/fixtures/get_menu.json";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  history.replaceState(null, "", "/");
});
// The browser's sign that a page came back from the back/forward cache.
const restored = () => new PageTransitionEvent("pageshow", { persisted: true });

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
    fireEvent(window, restored());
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

const idle: CheckoutState = { updating: false, expired: false, busy: false };
const commands = () => ({
  open: vi.fn(),
  approve: vi.fn(),
  decline: vi.fn(),
  schedule: vi.fn(),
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
    checkout: idle,
    actions: commands(),
  };
  render(createElement(CartPanel, props));
  const label = await screen.findByText(
    /Sample Dosa contains dairy, which you avoid/,
  );
  expect(label).toBeTruthy();
  expect(screen.queryByText(/Plain rice (is|contains)/)).toBeNull();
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

it("shows what a quantity change will leave while its write runs, then the server's cart", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  let arrive!: (c: Cart) => void;
  request.mockReturnValueOnce(new Promise((resolve) => (arrive = resolve)));
  const held = result.current.cart!;
  let done!: Promise<void>;
  act(() => {
    done = result.current.write(edit(held, "D0001", 3));
  });
  expect(result.current.pending?.items[0]).toMatchObject({
    quantity: 3,
    line_total_paise: 54000,
  });
  expect(result.current.pending?.total_paise).toBe(58000);
  // The cart the server sent stays the cart: only what is drawn runs ahead.
  expect(result.current.cart).toBe(held);
  expect(result.current.disabled).toBe(true);
  expect(result.current.status).toBe("");
  const answer = {
    ...cart,
    cart_version: 2,
    items: [{ ...cart.items[0], quantity: 3, line_total_paise: 54000 }],
    subtotal_paise: 54000,
    total_paise: 54000,
    fees_paise: 0,
  } as Cart;
  await act(async () => {
    arrive(answer);
    await done;
  });
  expect(result.current.pending).toBeUndefined();
  expect(result.current.cart).toEqual(answer);
  expect(result.current.status).toBe("Cart updated.");
  expect(request.mock.calls.map((c) => c[1] ?? "GET")).toEqual(["GET", "PUT"]);
});

it("keeps the predicted cart on a repeated write until the cart is read again", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(cart);
  const { result } = renderHook(() => useCart(api));
  await waitFor(() => expect(result.current.stale).toBe(false));
  request.mockRejectedValueOnce(new TypeError("Failed to fetch"));
  await act(() => result.current.write(edit(result.current.cart!, "D0001", 3)));
  const again = result.current.retry!;
  const answer = {
    ...cart,
    cart_version: 2,
    items: [{ ...cart.items[0], quantity: 3, line_total_paise: 54000 }],
    subtotal_paise: 54000,
    total_paise: 54000,
  } as Cart;
  let read!: (c: Cart) => void;
  request
    .mockResolvedValueOnce(answer)
    .mockReturnValueOnce(new Promise((resolve) => (read = resolve)));
  let done!: Promise<void>;
  act(() => {
    done = result.current.write(again);
  });
  // The first read, the lost write and its check, the repeated write, and its read.
  await waitFor(() => expect(request).toHaveBeenCalledTimes(5));
  expect(result.current.pending?.items[0].quantity).toBe(3);
  await act(async () => {
    read(answer);
    await done;
  });
  expect(result.current.pending).toBeUndefined();
  expect(result.current.cart).toEqual(answer);
});

it.each([
  [
    "refused",
    new Failure(
      409,
      { code: "BUDGET_EXCEEDED", message: "Over the cap" },
      "",
      null,
    ),
    "Over the cap",
  ],
  [
    "lost",
    new TypeError("Failed to fetch"),
    "Connection interrupted. Checking the cart before retrying.",
  ],
])(
  "puts the cart back when a quantity change is %s",
  async (_name, failure, said) => {
    const api = new Api(vi.fn());
    const request = vi.spyOn(api, "request").mockResolvedValue(cart);
    const { result } = renderHook(() => useCart(api));
    await waitFor(() => expect(result.current.stale).toBe(false));
    let fail!: (e: Error) => void;
    request.mockReturnValueOnce(new Promise((_, reject) => (fail = reject)));
    const held = result.current.cart!;
    let done!: Promise<void>;
    act(() => {
      done = result.current.write(edit(held, "D0001", 0));
    });
    expect(result.current.pending?.items).toEqual([]);
    await act(async () => {
      fail(failure);
      await done;
    });
    expect(result.current.pending).toBeUndefined();
    expect(result.current.cart).toBe(held);
    expect(result.current.error).toBe(said);
  },
);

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
    fireEvent(window, restored());
  });
  expect(request).toHaveBeenCalledTimes(2);
  expect(result.current.disabled).toBe(false);
  await act(async () => arrive({ ...cart, cart_version: 9 } as Cart));
  expect(result.current.cart?.cart_version).toBe(9);
});

it("starts the session, the profile and the cart together", async () => {
  const order: string[] = [];
  let sessionArrives!: (s: typeof session) => void;
  vi.spyOn(Api.prototype, "session").mockImplementation(() => {
    order.push("/session");
    return new Promise((resolve) => (sessionArrives = resolve));
  });
  let profileArrives!: (p: ProfileView) => void;
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) => {
    order.push(path);
    if (path === "/profile")
      return new Promise((resolve) => (profileArrives = resolve));
    return cart;
  });
  render(createElement(Page));
  // All three are on their way before the session check answers.
  expect(order).toEqual(["/session", "/profile", "/cart"]);
  await act(async () => sessionArrives(session));
  expect(screen.queryByLabelText("Message Genie")).toBeNull();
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
  fireEvent.click(await screen.findByRole("menuitem", { name: "Preferences" }));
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

const reviewOf = (c: Cart) =>
  ({
    display_ref: "rv_1",
    step: "review",
    cart: c,
    address: {
      label: "Home",
      street: "12 Test Road",
      locality: "Kothrud",
      city: "Pune",
    },
    destination_label: "Home",
    expires_at: new Date(Date.now() + 300_000).toISOString(),
    delivery_window: null,
    order_at: null,
  }) as unknown as ReviewRequired;
// One turn's reply, as the server streams it.
function stream(request: TurnRequest, ...frames: [string, unknown][]) {
  const text = frames
    .map(([type, payload], n) => {
      const event = {
        turn_id: request.turn_id,
        conversation_id: "conversation-1",
        seq: n + 1,
        type,
        payload,
      };
      return "id: " + (n + 1) + "\ndata: " + JSON.stringify(event) + "\n\n";
    })
    .join("");
  return new Response(text, {
    headers: { "content-type": "text/event-stream" },
  });
}
it("reviews the order inside the cart, which stays editable", async () => {
  mountPage();
  const sent: TurnRequest[] = [];
  vi.spyOn(Api.prototype, "send").mockImplementation(
    async (_path, _method, body) => {
      const request = body as TurnRequest;
      sent.push(request);
      return stream(
        request,
        ["review_required", reviewOf(cart as Cart)],
        ["done", { state: "completed" }],
      );
    },
  );
  const panel = within(
    await screen.findByRole("complementary", { name: "Your cart" }),
  );
  fireEvent.click(await panel.findByRole("button", { name: /^Review order/ }));
  const section = await panel.findByRole("region", { name: "Order review" });
  expect(sent[0].action).toEqual({ kind: "review", cart_id: cart.cart_id });
  expect(screen.getAllByRole("region", { name: "Order review" })).toEqual([
    section,
  ]);
  expect(panel.queryByRole("button", { name: /^Review order/ })).toBeNull();
  await waitFor(() =>
    expect(
      panel.getByRole<HTMLButtonElement>("button", {
        name: /^Confirm order · ₹400/,
      }).disabled,
    ).toBe(false),
  );
  for (const name of ["Increase Sample Dosa", "Decrease Sample Dosa"])
    expect(
      panel.getByRole<HTMLButtonElement>("button", { name }).disabled,
    ).toBe(false);
  expect(
    screen.getByRole("button", { name: /^Review order · ₹400 · View cart/ }),
  ).toBeTruthy();
  fireEvent.click(panel.getByRole("button", { name: /^Confirm order/ }));
  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toMatchObject({
    action: { kind: "approve" },
    display_ref: "rv_1",
  });
});
it("follows a cart change under an open review with one cart write and one typed review turn", async () => {
  mountPage();
  const request = vi.mocked(Api.prototype.request);
  const more = {
    ...cart,
    cart_version: 2,
    items: [{ ...cart.items[0], quantity: 3, line_total_paise: 54000 }],
    subtotal_paise: 54000,
    total_paise: 58000,
  } as Cart;
  const sent: TurnRequest[] = [];
  vi.spyOn(Api.prototype, "send").mockImplementation(
    async (_path, _method, body) => {
      const turn = body as TurnRequest;
      sent.push(turn);
      return stream(
        turn,
        [
          "review_required",
          reviewOf(sent.length === 1 ? (cart as Cart) : more),
        ],
        ["done", { state: "completed" }],
      );
    },
  );
  const panel = within(
    await screen.findByRole("complementary", { name: "Your cart" }),
  );
  const control = (name: string | RegExp) =>
    panel.getByRole<HTMLButtonElement>("button", { name });
  fireEvent.click(await panel.findByRole("button", { name: /^Review order/ }));
  await panel.findByRole("region", { name: "Order review" });
  await waitFor(() =>
    expect(control("Increase Sample Dosa").disabled).toBe(false),
  );
  let arrive!: (c: Cart) => void;
  request.mockClear();
  request.mockImplementation(async (path, method) =>
    method === "PUT"
      ? new Promise((resolve) => (arrive = resolve))
      : path === "/profile"
        ? profile
        : cart,
  );
  fireEvent.click(control("Increase Sample Dosa"));
  // The write is running: the cart draws what it should leave, and nothing can be
  // approved. The chat still holds the server's cart, so no review is asked for yet.
  // The line and the subtotal.
  expect(panel.getAllByText("₹540")).toHaveLength(2);
  expect(control(/^Confirm order · ₹580/).disabled).toBe(true);
  expect(sent).toHaveLength(1);
  await act(async () => arrive(more));
  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toEqual({
    turn_id: expect.any(String),
    conversation_id: "conversation-1",
    action: { kind: "refresh_review", cart_id: cart.cart_id },
  });
  await waitFor(() =>
    expect(control(/^Confirm order · ₹580/).disabled).toBe(false),
  );
  expect(sent).toHaveLength(2);
  expect(request.mock.calls.filter((c) => (c[1] ?? "GET") !== "GET")).toEqual([
    [
      "/cart",
      "PUT",
      {
        cart_id: cart.cart_id,
        expected_cart_version: 1,
        idempotency_key: expect.any(String),
        items: [{ dish_id: "D0001", quantity: 3 }],
      },
      undefined,
    ],
  ]);
  expect(request.mock.calls.filter((c) => c[0] === "/cart")).toHaveLength(1);
});
it("draws the cart a running write should leave, and reads no menu for it", async () => {
  const api = new Api(vi.fn());
  const request = vi.spyOn(api, "request").mockResolvedValue(menu);
  const kept = { ...cart.items[0], dish_id: "second", name: "Plain rice" };
  const held = {
    ...cart,
    items: [cart.items[0], kept],
    subtotal_paise: 72000,
    total_paise: 72000,
    blockers: ["DISH_UNAVAILABLE"],
  } as Cart;
  const props = {
    api,
    cart: held,
    profile,
    write: vi.fn(),
    disabled: true,
    swap: vi.fn(),
    clearSwap: vi.fn(),
    checkout: idle,
    actions: commands(),
  };
  const { rerender } = render(createElement(CartPanel, props));
  await waitFor(() => expect(request).toHaveBeenCalledTimes(1));
  const pending = {
    ...held,
    items: [kept],
    subtotal_paise: 36000,
    total_paise: 36000,
  };
  rerender(createElement(CartPanel, { ...props, pending }));
  await act(async () => {});
  expect(screen.queryByText("Sample Dosa")).toBeNull();
  expect(screen.getByText("Plain rice")).toBeTruthy();
  expect(screen.getByText("Total").parentElement!.textContent).toBe(
    "Total₹360",
  );
  expect(request).toHaveBeenCalledTimes(1);
});
function panelWith(checkout: CheckoutState, close = vi.fn()) {
  const actions = commands();
  render(
    createElement(
      CloseCart.Provider,
      { value: close },
      createElement(CartPanel, {
        api: new Api(vi.fn()),
        cart: cart as Cart,
        profile,
        write: vi.fn(),
        disabled: false,
        swap: vi.fn(),
        clearSwap: vi.fn(),
        checkout,
        actions,
      }),
    ),
  );
  return { actions, close };
}
it("asks for a review from the cart and keeps the phone sheet open", () => {
  const { actions, close } = panelWith(idle);
  expect(screen.queryByText("The last review expired.")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: /^Review order/ }));
  expect(actions.open).toHaveBeenCalledOnce();
  expect(close).not.toHaveBeenCalled();
});
it("keeps the checkout in place, locked, while the review is read again", () => {
  // The review being replaced priced one dosa fewer than the cart on screen.
  const previous = reviewOf({ ...cart, total_paise: 22000 } as Cart);
  const { actions } = panelWith({
    ...idle,
    updating: true,
    busy: true,
    previous,
  });
  const section = screen.getByRole("region", { name: "Order review" });
  expect(screen.getByRole("status").textContent).toBe("Updating your review…");
  expect(section.textContent).not.toContain("Expires");
  expect(section.textContent).toContain("Total₹400");
  expect(section.textContent).not.toContain("₹220");
  const confirm = screen.getByRole<HTMLButtonElement>("button", {
    name: /^Confirm order · ₹400/,
  });
  expect(confirm.disabled).toBe(true);
  fireEvent.click(confirm);
  expect(actions.approve).not.toHaveBeenCalled();
  expect(
    screen.getByRole<HTMLButtonElement>("button", { name: "Decline" }).disabled,
  ).toBe(true);
  expect(screen.queryByRole("button", { name: /^Review order/ })).toBeNull();
});
it("says the last review expired and offers a new one", () => {
  const { actions } = panelWith({ ...idle, expired: true });
  expect(screen.getByText("The last review expired.")).toBeTruthy();
  expect(screen.queryByRole("region", { name: "Order review" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: /^Review order/ }));
  expect(actions.open).toHaveBeenCalledOnce();
});
it("draws the checkout it is given and passes its buttons on", () => {
  const { actions } = panelWith({ ...idle, review: reviewOf(cart as Cart) });
  expect(screen.getByRole("region", { name: "Order review" })).toBeTruthy();
  expect(screen.getAllByText("Total")).toHaveLength(1);
  expect(screen.queryByRole("button", { name: "Schedule" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Decline" }));
  expect(actions.decline).toHaveBeenCalledOnce();
});
