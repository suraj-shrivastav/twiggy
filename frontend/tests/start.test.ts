// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import Page from "../src/app/page";
import type { Cart, ProfileView } from "../src/lib/generated/contracts";
import filled from "../../backend/tests/commerce/fixtures/view_cart.json";
import menu from "../../backend/tests/commerce/fixtures/get_menu.json";
import found from "../../backend/tests/commerce/fixtures/search_restaurants.json";

const cart = filled as Cart;
const empty: Cart = {
  ...cart,
  items: [],
  restaurant_id: null,
  subtotal_paise: 0,
  fees_paise: 0,
  total_paise: 0,
};
const session = {
  authenticated: true,
  actor_id: "one",
  profile_complete: true,
  features: {},
  csrf_token: "nonce",
};
const profile: ProfileView = {
  city: "Pune",
  diet: "veg",
  allergens: [],
  revision: 1,
  default_budget_paise: 50000,
  address: null,
};
const refused = (status: number, code: string) =>
  Response.json({ error: { code, message: code } }, { status });
type Answer = Response | Promise<Response> | undefined;
// The server as the page's requests reach it. `special` answers first; what it leaves
// gets a signed-in account with a cart. Returns every request, in the order it was sent.
function serve(
  special: (path: string, init: RequestInit) => Answer = () => undefined,
) {
  const asked: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit) => {
      const path = url.replace("/api", "");
      asked.push(path);
      const answer = await special(path, init);
      if (answer) return answer;
      if (path === "/session") return Response.json(session);
      if (path === "/profile") return Response.json(profile);
      if (path === "/cart") return Response.json(cart);
      if (path.startsWith("/orders"))
        return Response.json({ orders: [], next_cursor: null });
      if (path.endsWith("/menu?limit=1")) return Response.json(menu);
      return refused(404, "NOT_FOUND");
    }),
  );
  return asked;
}
const count = (asked: string[], path: string) =>
  asked.filter((p) => p === path).length;
const NAME = "/restaurants/R001/menu?limit=1";
const drawn = () =>
  waitFor(() => expect(screen.getByText(/Order cap/)).toBeTruthy());
const panel = () =>
  within(screen.getByRole("complementary", { name: "Your cart" }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  history.replaceState(null, "", "/");
});

it("asks for the session, the profile and the cart in one round", async () => {
  let arrive!: (r: Response) => void;
  const asked = serve((path) =>
    path === "/session" ? new Promise((r) => (arrive = r)) : undefined,
  );
  render(createElement(Page));
  // The session check has not answered, and the other two are already on their way.
  expect([...asked].sort()).toEqual(["/cart", "/profile", "/session"]);
  await act(async () => arrive(Response.json(session)));
  expect(await screen.findByLabelText("Message Genie")).toBeTruthy();
  await drawn();
  for (const path of ["/session", "/profile", "/cart"])
    expect(count(asked, path)).toBe(1);
});

it.each(["before", "after"])(
  "shows a signed-out visitor the sign-in form when the early reads are refused %s the session answers",
  async (order) => {
    let arrive!: (r: Response) => void;
    const anonymous = Response.json({
      ...session,
      authenticated: false,
      actor_id: null,
      profile_complete: false,
    });
    const held: (() => void)[] = [];
    const asked = serve((path) => {
      if (path === "/session") return new Promise((r) => (arrive = r));
      return new Promise((r) =>
        held.push(() => r(refused(401, "UNAUTHENTICATED"))),
      );
    });
    HTMLDialogElement.prototype.showModal ??= () => {};
    HTMLDialogElement.prototype.close ??= () => {};
    history.replaceState(null, "", "/#signin");
    render(createElement(Page));
    await waitFor(() => expect(held).toHaveLength(2));
    const refuse = () => act(async () => held.forEach((answer) => answer()));
    if (order === "before") await refuse();
    await act(async () => arrive(anonymous));
    if (order === "after") await refuse();
    expect(await screen.findByLabelText("Email")).toBeTruthy();
    expect(screen.queryByText(/session expired/i)).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    // Nothing started the page again.
    expect(count(asked, "/session")).toBe(1);
  },
);

it("opens the preferences for a signed-in person who has saved none", async () => {
  const asked = serve((path) =>
    path === "/session"
      ? Response.json({
          ...session,
          profile_complete: false,
          features: { memory: true },
        })
      : path === "/profile" || path === "/cart"
        ? refused(404, "NOT_FOUND")
        : undefined,
  );
  render(createElement(Page));
  expect(
    await screen.findByRole("heading", { name: "Your preferences" }),
  ).toBeTruthy();
  await act(async () => {});
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.queryByText(/session expired/i)).toBeNull();
  expect(count(asked, "/session")).toBe(1);
  // A first visit has no habits to show and no agent to connect yet.
  expect(screen.queryByText("Your food habits")).toBeNull();
  expect(screen.queryByText("View external access")).toBeNull();
  expect(screen.getByRole("button", { name: "Sign out" })).toBeTruthy();
});

it("sends no early reads when a reset link opens the page", async () => {
  history.replaceState(null, "", "/?auth=reset");
  const asked = serve();
  render(createElement(Page));
  expect(await screen.findByLabelText("New password")).toBeTruthy();
  await act(async () => {});
  expect(asked).toEqual(["/session"]);
});

it("reads nothing again when the browser shows a freshly loaded page", async () => {
  const asked = serve();
  render(createElement(Page));
  await drawn();
  // Every first load fires this once, with nothing restored.
  await act(async () => {
    fireEvent(window, new PageTransitionEvent("pageshow"));
  });
  for (const path of ["/session", "/profile", "/cart"])
    expect(count(asked, path)).toBe(1);
});

it("checks the session and the cart again on a page restored from the back/forward cache", async () => {
  const asked = serve();
  render(createElement(Page));
  await drawn();
  await act(async () => {
    fireEvent(window, new PageTransitionEvent("pageshow", { persisted: true }));
  });
  for (const path of ["/session", "/profile", "/cart"])
    expect(count(asked, path)).toBe(2);
});

it("asks for the restaurant's name once, also when the workspace starts again", async () => {
  // jsdom has no modal dialogs.
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  const asked = serve((path, init) =>
    path === "/profile" && init.method === "PUT"
      ? Response.json({ ...profile, revision: 2 })
      : undefined,
  );
  render(createElement(Page));
  await drawn();
  expect(
    await panel().findByRole("heading", { name: "Sample Kitchen" }),
  ).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /^Profile/ }));
  fireEvent.click(await screen.findByRole("menuitem", { name: "Preferences" }));
  await act(async () => {
    fireEvent.click(await screen.findByText("Save preferences"));
  });
  // The save starts the workspace again, with the cart read again.
  await waitFor(() => expect(count(asked, "/cart")).toBe(2));
  expect(
    await panel().findByRole("heading", { name: "Sample Kitchen" }),
  ).toBeTruthy();
  expect(count(asked, NAME)).toBe(1);
});

it("names the restaurant from the dish chosen in the menus, without asking", async () => {
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  const asked = serve((path) =>
    path === "/cart"
      ? Response.json(empty)
      : path.startsWith("/restaurants?")
        ? Response.json(found)
        : path === "/cart/items"
          ? Response.json({ ...cart, cart_version: 2 })
          : undefined,
  );
  render(createElement(Page));
  await drawn();
  fireEvent.click(screen.getByRole("button", { name: "Menus" }));
  fireEvent.click(
    await screen.findByRole("button", { name: "Find dishes", hidden: true }),
  );
  fireEvent.click(
    await screen.findByRole("button", { name: "Add", hidden: true }),
  );
  expect(
    await panel().findByRole("heading", { name: "Sample Kitchen" }),
  ).toBeTruthy();
  expect(count(asked, NAME)).toBe(0);
});

it("names the restaurant from Genie's cards, without asking", async () => {
  const kitchen = found.restaurants[0];
  const asked = serve((path, init) => {
    if (path === "/cart") return Response.json(empty);
    if (path !== "/chat/turns") return;
    const turn = JSON.parse(String(init.body)).turn_id;
    const frames = [
      [
        "recommendations",
        {
          recommendation_id: "rec-1",
          cards: [
            {
              restaurant: { ...kitchen.restaurant, name: "Chaat Hub 1" },
              dish: kitchen.matching_dishes[0],
              rank: 1,
              reason: "Within budget",
            },
          ],
        },
      ],
      ["cart_updated", { cart: { ...cart, cart_version: 2 } }],
      ["done", { state: "completed" }],
    ].map(([type, payload], n) => {
      const event = {
        turn_id: turn,
        conversation_id: "conversation-1",
        seq: n + 1,
        type,
        payload,
      };
      return "id: " + (n + 1) + "\ndata: " + JSON.stringify(event) + "\n\n";
    });
    return new Response(frames.join(""), {
      headers: { "content-type": "text/event-stream" },
    });
  });
  render(createElement(Page));
  await drawn();
  fireEvent.change(screen.getByLabelText("Message Genie"), {
    target: { value: "A dosa, please" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send message" }));
  expect(
    await panel().findByRole("heading", { name: "Chaat Hub 1" }),
  ).toBeTruthy();
  expect(count(asked, NAME)).toBe(0);
});
