// @vitest-environment jsdom
import { createElement, Fragment } from "react";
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
import { readFileSync } from "node:fs";
import Page from "../src/app/page";
import { Conversation } from "../src/features/chat/Conversation";
import { Checkout } from "../src/features/checkout/Checkout";
import {
  useCheckout,
  type CheckoutControl,
  type CheckoutState,
} from "../src/features/checkout/useCheckout";
import { useOrderFeed } from "../src/features/orders/useOrderFeed";
import { Api, Failure } from "../src/lib/api";
import { streams } from "./eventsource";
import type {
  Cart,
  Order,
  ProfileView,
  ReviewRequired,
  StreamEvent,
  TurnRequest,
} from "../src/lib/generated/contracts";

const fixtures: StreamEvent[] = JSON.parse(
  readFileSync("../backend/tests/core/fixtures/chat_events.json", "utf8"),
);
const reviewEvent = fixtures.find((e) => e.type === "review_required")!;
const offerEvent = fixtures.find((e) => e.type === "replacement_required")!;
const review = {
  ...(reviewEvent.payload as ReviewRequired),
  expires_at: new Date(Date.now() + 300_000).toISOString(),
};
const cart: Cart = review.cart;
const profile: ProfileView = {
  city: "Pune",
  diet: "veg",
  allergens: [],
  revision: 1,
  default_budget_paise: 50000,
  address: {
    city: "Pune",
    label: "Home",
    street: "Street",
    locality: "Locality",
    revision: 1,
    serviceable: true,
  },
};
const CONVERSATION = fixtures[0].conversation_id;

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

type Frame = [type: string, payload: unknown];
function sse(request: TurnRequest, frames: Frame[], close = true) {
  let control!: ReadableStreamDefaultController<Uint8Array>;
  let seq = 0;
  const push = ([type, payload]: Frame) => {
    seq++;
    const event = {
      turn_id: request.turn_id,
      conversation_id: CONVERSATION,
      seq,
      type,
      payload,
    };
    control.enqueue(
      new TextEncoder().encode(
        "id: " + seq + "\ndata: " + JSON.stringify(event) + "\n\n",
      ),
    );
  };
  const body = new ReadableStream<Uint8Array>({
    start(c) {
      control = c;
      frames.forEach(push);
      if (close) c.close();
    },
  });
  const response = new Response(body, {
    headers: { "content-type": "text/event-stream" },
  });
  return { response, push, close: () => control.close() };
}
const done = (state: "completed" | "failed"): Frame => ["done", { state }];
const unavailable: Frame = [
  "error",
  {
    recoverable: true,
    error: {
      code: "TEMPORARILY_UNAVAILABLE",
      message: "Genie is temporarily unavailable.",
    },
  },
];
const failure = (status: number, code: string) =>
  new Failure(status, { code, message: code }, "trace", null);

function mount(
  options: {
    cart?: Cart;
    latest?: Cart;
    voice?: boolean;
    tracking?: boolean;
  } = {},
) {
  const api = new Api(vi.fn());
  const sent: TurnRequest[] = [];
  const send = vi.spyOn(api, "send");
  const request = vi.spyOn(api, "request");
  const current = options.cart ?? cart;
  const refresh = vi.fn(async () => options.latest ?? current);
  const apply = vi.fn((next: Cart): Cart | undefined => next);
  // What the real wiring holds, for the tests to read and to command.
  const stage = {} as { state: CheckoutState; control: CheckoutControl };
  // The chat beside the checkout, wired as in the workspace.
  function Stage({ shown }: { shown: Cart }) {
    const { state, report, control, actions } = useCheckout();
    const feed = useOrderFeed(api, !!options.tracking);
    stage.state = state;
    stage.control = actions;
    return createElement(
      Fragment,
      null,
      createElement(
        "div",
        { "data-testid": "chat" },
        createElement(Conversation, {
          api,
          cart: shown,
          profile,
          disabled: false,
          refresh,
          track: vi.fn(),
          apply,
          choose: vi.fn(),
          lock: vi.fn(),
          control,
          checkout: report,
          voice: options.voice,
          speech: options.voice,
          feed,
        }),
      ),
      state.review &&
        createElement(Checkout, {
          review: state.review,
          cart: shown,
          actions,
          disabled: state.busy,
          scheduling: true,
        }),
    );
  }
  const page = (shown: Cart) => createElement(Stage, { shown });
  const { rerender } = render(page(current));
  // The person changed the cart in the cart panel.
  const change = (next: Cart) => rerender(page(next));
  const answer = (...replies: ((r: TurnRequest) => Response | Error)[]) =>
    send.mockImplementation(async (_path, _method, body) => {
      sent.push(body as TurnRequest);
      const reply = (replies[sent.length - 1] ?? replies.at(-1)!)(
        body as TurnRequest,
      );
      if (reply instanceof Error) throw reply;
      return reply;
    });
  return { sent, request, refresh, apply, stage, answer, change };
}
function say(text: string) {
  fireEvent.change(screen.getByLabelText("Message Genie"), {
    target: { value: text },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send message" }));
}
const button = (name: string | RegExp) => screen.findByRole("button", { name });
const absent = (name: string | RegExp) =>
  expect(screen.queryByRole("button", { name })).toBeNull();

it("opens the signed-in workspace on the chat", async () => {
  vi.spyOn(Api.prototype, "session").mockResolvedValue({
    authenticated: true,
    actor_id: "one",
    profile_complete: true,
    features: {},
    csrf_token: "nonce",
  });
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile" ? profile : cart,
  );
  render(createElement(Page));
  expect(await screen.findByLabelText("Message Genie")).toBeTruthy();
});

it("shows progress until the turn ends", async () => {
  const chat = mount();
  let live!: ReturnType<typeof sse>;
  chat.answer((r) => {
    live = sse(
      r,
      [["tool_started", { call_id: "c1", label: "Searching menus" }]],
      false,
    );
    return live.response;
  });
  say("dinner");
  expect(await screen.findByText("Searching menus…")).toBeTruthy();
  expect(screen.getByText(/genie is working/i)).toBeTruthy();
  live.push(["text_delta", { text: "Here." }]);
  live.push(done("completed"));
  live.close();
  await waitFor(() =>
    expect(screen.queryByText(/genie is working/i)).toBeNull(),
  );
  expect(screen.getByText("Searching menus · Unverified")).toBeTruthy();
});

it("takes the cart a turn sends, without reading it again", async () => {
  const chat = mount();
  let live!: ReturnType<typeof sse>;
  chat.answer((r) => {
    live = sse(r, [["cart_updated", { cart }]], false);
    return live.response;
  });
  say("add it");
  await waitFor(() => expect(chat.apply).toHaveBeenCalledWith(cart));
  live.push(done("completed"));
  live.close();
  await waitFor(() =>
    expect(screen.queryByText(/genie is working/i)).toBeNull(),
  );
  expect(chat.refresh).not.toHaveBeenCalled();
});

it("reads the cart again when the one a turn sent is out of date", async () => {
  const chat = mount();
  chat.apply.mockReturnValue(undefined);
  chat.answer(
    (r) => sse(r, [["cart_updated", { cart }], done("completed")]).response,
  );
  say("add it");
  await waitFor(() => expect(chat.refresh).toHaveBeenCalledTimes(1));
});

it("puts the reviewed cart in place before showing its review", async () => {
  const chat = mount();
  chat.answer(
    (r) => sse(r, [["review_required", review], done("completed")]).response,
  );
  say("review my order");
  expect(await button(/^Confirm order/)).toBeTruthy();
  expect(chat.apply).toHaveBeenCalledWith(review.cart);
  expect(chat.refresh).not.toHaveBeenCalled();
});

it("reads the cart again after a turn that failed", async () => {
  const chat = mount();
  chat.answer((r) => sse(r, [unavailable, done("failed")]).response);
  say("dinner");
  await button("Try again");
  expect(chat.refresh).toHaveBeenCalledTimes(1);
});

it("retries a failed turn as a new turn while the cart is unchanged", async () => {
  const chat = mount();
  chat.answer((r) => sse(r, [unavailable, done("failed")]).response);
  say("dinner under 300");
  fireEvent.click(await button("Try again"));
  await waitFor(() => expect(chat.sent).toHaveLength(2));
  expect(chat.sent[1].text).toBe("dinner under 300");
  expect(chat.sent[1].turn_id).not.toBe(chat.sent[0].turn_id);
  expect(chat.sent[1].conversation_id).toBe(CONVERSATION);
});

it("does not repeat a failed turn that already changed the cart", async () => {
  const chat = mount({ latest: { ...cart, cart_version: 99 } });
  chat.answer((r) => sse(r, [unavailable, done("failed")]).response);
  say("add one more");
  expect(await screen.findByText(/cart changed/i)).toBeTruthy();
  absent("Try again");
});

it("never retries an approval blindly", async () => {
  const chat = mount();
  chat.answer(
    (r) => sse(r, [["review_required", review], done("completed")]).response,
    (r) => sse(r, [unavailable, done("failed")]).response,
  );
  say("review my order");
  fireEvent.click(await button(/^Confirm order/));
  expect(await screen.findByText(/check orders/i)).toBeTruthy();
  absent("Try again");
  fireEvent.click(await button("Refresh review"));
  await waitFor(() => expect(chat.sent).toHaveLength(3));
  expect(chat.sent[2].action).toEqual({
    kind: "refresh_review",
    cart_id: cart.cart_id,
  });
});

it("reports a rejected request at once, without polling for it", async () => {
  const chat = mount();
  chat.answer(() => failure(409, "CART_CONFLICT"));
  say("dinner");
  expect(await screen.findByText(/still working on/i)).toBeTruthy();
  expect(await button("Try again")).toBeTruthy();
  expect(chat.request).not.toHaveBeenCalled();
});

it("shows a message once when it is tried again", async () => {
  const chat = mount();
  chat.answer(
    () => failure(409, "CART_CONFLICT"),
    (r) =>
      sse(r, [["text_delta", { text: "Here." }], done("completed")]).response,
  );
  say("dinner please");
  fireEvent.click(await button("Try again"));
  expect(await screen.findByText("Here.")).toBeTruthy();
  expect(chat.sent).toHaveLength(2);
  expect(chat.sent[1].turn_id).not.toBe(chat.sent[0].turn_id);
  expect(screen.getAllByText("dinner please")).toHaveLength(1);
});

it("starts a new conversation when the server no longer has this one", async () => {
  const chat = mount();
  chat.answer(
    (r) => sse(r, [done("completed")]).response,
    () => failure(404, "NOT_FOUND"),
  );
  say("hello");
  await waitFor(() =>
    expect(screen.queryByText(/genie is working/i)).toBeNull(),
  );
  say("again");
  fireEvent.click(await button("Try again"));
  await waitFor(() => expect(chat.sent).toHaveLength(3));
  expect(chat.sent[2].conversation_id).toBeUndefined();
});

it("resends the identical turn when the server never received it", async () => {
  const chat = mount();
  chat.answer(
    () => new TypeError("offline"),
    (r) => sse(r, [done("completed")]).response,
  );
  chat.request.mockRejectedValue(failure(404, "NOT_FOUND"));
  say("dinner");
  expect(
    await screen.findByText(/did not receive/i, {}, { timeout: 8000 }),
  ).toBeTruthy();
  fireEvent.click(await button("Try again"));
  await waitFor(() => expect(chat.sent).toHaveLength(2));
  expect(chat.sent[1]).toEqual(chat.sent[0]);
}, 15000);

const status = (request: TurnRequest, over: object) => ({
  turn_id: request.turn_id,
  conversation_id: CONVERSATION,
  state: "completed",
  recovery: "resolved",
  last_seq: 3,
  cart,
  order: null,
  review: null,
  error: null,
  ...over,
});

it("restores the current review after a dropped stream", async () => {
  const chat = mount();
  chat.answer((r) => sse(r, []).response);
  chat.request.mockImplementation(async () => status(chat.sent[0], { review }));
  say("review my order");
  expect(await button(/^Confirm order/)).toBeTruthy();
});

it("says a recovered turn finished, without asking for a review", async () => {
  const chat = mount();
  chat.answer((r) => sse(r, []).response);
  chat.request.mockImplementation(async () => status(chat.sent[0], {}));
  say("dinner");
  expect(await screen.findByText(/reply was lost/i)).toBeTruthy();
  expect(screen.queryByText(/fresh review/i)).toBeNull();
  absent("Try again");
});

it("offers to clear the cart, which is what the server does", async () => {
  const chat = mount();
  chat.answer(
    (r) =>
      sse(r, [
        [
          "replacement_required",
          {
            ...offerEvent.payload,
            cart_id: cart.cart_id,
            expected_cart_version: cart.cart_version,
            restaurant_id: "elsewhere",
            expires_at: review.expires_at,
          },
        ],
        done("completed"),
      ]).response,
  );
  say("add the dosa");
  expect(await button("Clear cart")).toBeTruthy();
  absent("Replace cart");
});

it("shows the reply without raw bold markers", async () => {
  const chat = mount();
  chat.answer(
    (r) =>
      sse(r, [
        ["text_delta", { text: "Try the **Bhel" }],
        ["text_delta", { text: " Puri** today." }],
        done("completed"),
      ]).response,
  );
  say("dinner");
  expect(await screen.findByText("Try the Bhel Puri today.")).toBeTruthy();
});

it("does not repeat a failed turn that changed an order", async () => {
  const chat = mount();
  const order = fixtures.find((e) => e.type === "order_updated")!.payload;
  chat.answer(
    (r) =>
      sse(r, [["order_updated", order], unavailable, done("failed")]).response,
  );
  say("cancel my last order");
  expect(await screen.findByText(/check orders/i)).toBeTruthy();
  absent("Try again");
});

const reviewed = (r: TurnRequest) =>
  sse(r, [["review_required", review], done("completed")]).response;

it("keeps the review when the server refuses the approval", async () => {
  const chat = mount();
  chat.answer(reviewed, () => failure(429, "RATE_LIMITED"));
  say("review my order");
  fireEvent.click(await button(/^Confirm order/));
  expect(await screen.findByText(/too many attempts/i)).toBeTruthy();
  expect(await button(/^Confirm order/)).toBeTruthy();
  absent("Try again");
});

it("keeps the replacement offer when the server refuses it", async () => {
  const chat = mount();
  chat.answer(
    (r) =>
      sse(r, [
        [
          "replacement_required",
          {
            ...offerEvent.payload,
            cart_id: cart.cart_id,
            expected_cart_version: cart.cart_version,
            restaurant_id: "elsewhere",
            expires_at: review.expires_at,
          },
        ],
        done("completed"),
      ]).response,
    () => failure(409, "CART_CONFLICT"),
  );
  say("add the dosa");
  fireEvent.click(await button("Clear cart"));
  expect(await screen.findByText(/still working on/i)).toBeTruthy();
  expect(await button("Clear cart")).toBeTruthy();
  absent("Try again");
});

it("treats a question typed beside a review as a question", async () => {
  const chat = mount();
  chat.answer(reviewed, (r) => sse(r, [unavailable, done("failed")]).response);
  say("review my order");
  await button(/^Confirm order/);
  say("what is the ETA?");
  expect(await button("Try again")).toBeTruthy();
  expect(screen.queryByText(/check orders/i)).toBeNull();
});

it("shows the review again when an approval never arrived", async () => {
  const chat = mount();
  chat.answer(reviewed, () => new TypeError("offline"));
  chat.request.mockRejectedValue(failure(404, "NOT_FOUND"));
  say("review my order");
  fireEvent.click(await button(/^Confirm order/));
  expect(
    await screen.findByText(/did not receive/i, {}, { timeout: 8000 }),
  ).toBeTruthy();
  expect(await button(/^Confirm order/)).toBeTruthy();
  absent("Try again");
}, 15000);

it("waits for a resent turn that is still running", async () => {
  const chat = mount();
  chat.answer(
    () => new TypeError("offline"),
    (r) => sse(r, [unavailable, done("failed")]).response,
  );
  chat.request.mockRejectedValue(failure(404, "NOT_FOUND"));
  say("add one more");
  await screen.findByText(/did not receive/i, {}, { timeout: 8000 });
  chat.request.mockImplementation(async () => status(chat.sent[0], {}));
  fireEvent.click(await button("Try again"));
  expect(await screen.findByText(/reply was lost/i)).toBeTruthy();
  absent("Try again");
}, 15000);

it("reads aloud only the reply to a spoken turn", async () => {
  const aloud: string[] = [];
  vi.stubGlobal(
    "Audio",
    class {
      src = "";
      pause() {}
      removeAttribute() {}
      load() {}
      async play() {}
    },
  );
  vi.stubGlobal(
    "MediaRecorder",
    class {
      state = "inactive";
      mimeType = "audio/webm";
      ondataavailable?: (e: { data: Blob }) => void;
      onstop?: () => void;
      start() {
        this.state = "recording";
      }
      stop() {
        this.state = "inactive";
        this.ondataavailable?.({ data: new Blob(["sound"]) });
        this.onstop?.();
      }
    },
  );
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia: async () => ({ getTracks: () => [] }) },
  });
  const chat = mount({ voice: true });
  chat.request.mockImplementation(async (path, _method, body) => {
    if (path !== "/voice/speech") return { text: "dinner" };
    aloud.push((body as { text: string }).text);
    return { speech_id: "abc" };
  });
  chat.answer(
    (r) =>
      sse(r, [["text_delta", { text: "Here." }], done("completed")]).response,
  );
  say("typed");
  await waitFor(() => expect(chat.sent).toHaveLength(1));
  await waitFor(() =>
    expect(screen.queryByText(/genie is working/i)).toBeNull(),
  );
  expect(aloud).toEqual([]);
  fireEvent.click(await button("Start voice input"));
  fireEvent.click(await button("Stop recording"));
  await waitFor(() =>
    expect(
      (screen.getByLabelText("Message Genie") as HTMLInputElement).value,
    ).toBe("dinner"),
  );
  fireEvent.click(screen.getByRole("button", { name: "Send message" }));
  await waitFor(() => expect(aloud).toEqual(["Here."]));
});

it("reads the review again by itself when the person changes the cart", async () => {
  const chat = mount();
  const more = { ...cart, cart_version: cart.cart_version + 1 };
  const line: Frame = ["text_delta", { text: "Your order is 2 Masala Dosa." }];
  let live!: ReturnType<typeof sse>;
  chat.answer(
    (r) =>
      sse(r, [line, ["review_required", review], done("completed")]).response,
    (r) => {
      live = sse(r, [line], false);
      return live.response;
    },
  );
  say("review my order");
  await button(/^Confirm order/);
  const bubbles = screen.getByTestId("chat").querySelectorAll(".scroll > *");
  chat.change(more);
  await waitFor(() => expect(chat.sent).toHaveLength(2));
  expect(chat.sent[1].action).toEqual({
    kind: "refresh_review",
    cart_id: cart.cart_id,
  });
  // The reading runs: the cart panel is told, and the chat stays as it was.
  await waitFor(() => expect(live).toBeTruthy());
  await waitFor(() =>
    expect(chat.stage.state).toMatchObject({ updating: true, busy: true }),
  );
  // Nothing can be approved meanwhile; the cart panel is given the review being replaced.
  expect(chat.stage.state.review).toBeUndefined();
  expect(chat.stage.state.previous?.display_ref).toBe(review.display_ref);
  expect(screen.queryByText(/genie is working/i)).toBeNull();
  live.push(["review_required", { ...review, cart: more }]);
  live.push(done("completed"));
  live.close();
  expect(await button(/^Confirm order/)).toBeTruthy();
  expect(chat.stage.state.updating).toBe(false);
  expect(chat.stage.state.previous).toBeUndefined();
  expect(screen.getAllByText(/Your order is/)).toHaveLength(1);
  expect(
    screen.getByTestId("chat").querySelectorAll(".scroll > *"),
  ).toHaveLength(bubbles.length);
  expect(screen.queryByText(/expired or changed/i)).toBeNull();
  expect(chat.sent).toHaveLength(2);
});
it("shows in the chat why a quiet reading failed", async () => {
  const more = { ...cart, cart_version: cart.cart_version + 1 };
  // The cart the server holds is the changed one.
  const chat = mount({ latest: more });
  chat.answer(reviewed, (r) => sse(r, [unavailable, done("failed")]).response);
  say("review my order");
  await button(/^Confirm order/);
  chat.change(more);
  expect((await screen.findByRole("alert")).textContent).toBe(
    "Genie is temporarily unavailable.",
  );
  // The chat reports to the checkout in an effect, one render after the alert.
  await waitFor(() =>
    expect(chat.stage.state).toMatchObject({ updating: false, busy: false }),
  );
  expect(chat.stage.state.previous).toBeUndefined();
  absent(/^Confirm order/);
  expect(chat.sent).toHaveLength(2);
});
it("closes the review without an alarm when the cart is emptied", async () => {
  const chat = mount();
  chat.answer(
    (r) => sse(r, [["review_required", review], done("completed")]).response,
  );
  say("review my order");
  await button(/^Confirm order/);
  chat.change({ ...cart, cart_version: cart.cart_version + 1, items: [] });
  await waitFor(() => absent(/^Confirm order/));
  expect(screen.queryByRole("alert")).toBeNull();
  absent("Refresh review");
  expect(chat.sent).toHaveLength(1);
});

it("shows the review beside the chat, never inside it", async () => {
  const chat = mount();
  chat.answer(reviewed);
  say("review my order");
  await button(/^Confirm order/);
  expect(screen.getAllByRole("region", { name: "Order review" })).toHaveLength(
    1,
  );
  const scroll = within(screen.getByTestId("chat"));
  expect(scroll.queryByRole("region", { name: "Order review" })).toBeNull();
  expect(scroll.queryByRole("button", { name: /^Confirm order/ })).toBeNull();
  expect(chat.stage.state).toMatchObject({
    review: { display_ref: review.display_ref },
    updating: false,
    expired: false,
    busy: false,
  });
});

it("approves only the review on screen when commanded", async () => {
  const chat = mount();
  chat.answer(reviewed, (r) => sse(r, [done("completed")]).response);
  act(() => chat.stage.control.approve());
  act(() => chat.stage.control.decline());
  expect(chat.sent).toHaveLength(0);
  say("review my order");
  await button(/^Confirm order/);
  act(() => chat.stage.control.approve());
  await waitFor(() => expect(chat.sent).toHaveLength(2));
  expect(chat.sent[1]).toMatchObject({
    action: { kind: "approve" },
    display_ref: review.display_ref,
    step: review.step,
    conversation_id: CONVERSATION,
  });
});

it("asks for a review, declines it and sets its time when commanded", async () => {
  const chat = mount();
  chat.answer(reviewed);
  act(() => chat.stage.control.open());
  await button(/^Confirm order/);
  expect(chat.sent[0].action).toEqual({
    kind: "review",
    cart_id: cart.cart_id,
  });
  const at = new Date(Date.now() + 3_600_000).toISOString();
  act(() => chat.stage.control.schedule(at));
  await waitFor(() => expect(chat.sent).toHaveLength(2));
  expect(chat.sent[1].action).toEqual({
    kind: "refresh_review",
    cart_id: cart.cart_id,
    order_at: at,
  });
  expect(chat.sent[1].display_ref).toBeUndefined();
  fireEvent.click(await button("Decline"));
  await waitFor(() => expect(chat.sent).toHaveLength(3));
  expect(chat.sent[2]).toMatchObject({
    action: { kind: "decline" },
    display_ref: review.display_ref,
  });
});

it("reports a review that ran out of time, with no alert in the chat", async () => {
  const chat = mount();
  const brief = {
    ...review,
    expires_at: new Date(Date.now() + 1500).toISOString(),
  };
  chat.answer(
    (r) => sse(r, [["review_required", brief], done("completed")]).response,
  );
  say("review my order");
  await button(/^Confirm order/);
  await waitFor(() => expect(chat.stage.state.expired).toBe(true), {
    timeout: 5000,
  });
  expect(chat.stage.state.review).toBeUndefined();
  absent(/^Confirm order/);
  expect(screen.queryByRole("alert")).toBeNull();
  absent("Refresh review");
}, 10000);

const signedIn = (features: Record<string, unknown>) => ({
  authenticated: true,
  actor_id: "one",
  profile_complete: true,
  features,
  csrf_token: "nonce",
});
const order = (
  fixtures.find((e) => e.type === "order_updated")!.payload as { order: Order }
).order;
// The same order some minutes on, in another status.
const later = (status: string, minutes: number) =>
  ({
    ...order,
    status,
    updated_at: new Date(
      Date.parse(order.updated_at) + minutes * 60_000,
    ).toISOString(),
  }) as Order;
const at = "2026-12-22T12:20:00Z"; // 5:50 pm in India.
const ordered = (r: TurnRequest) =>
  sse(r, [["order_updated", { order }], done("completed")]).response;
const cards = () => screen.getByTestId("chat").querySelectorAll(".receipt");
const heading = (name: string) => screen.findByRole("heading", { name });

it("shows the newest snapshot on every card of an order, in the chat and under it", async () => {
  const opened = streams();
  const chat = mount({ tracking: true });
  opened[0].open();
  // The second turn's stream drops, so its order is read again and drawn under the chat.
  chat.answer(ordered, (r) => sse(r, []).response);
  chat.request.mockImplementation(async (path) =>
    path === "/orders/" + order.order_id
      ? { order, events: [] }
      : status(chat.sent[1], { order }),
  );
  say("order it");
  await heading("Order placed");
  say("and again");
  await waitFor(() => expect(cards()).toHaveLength(2));
  opened[0].send(later("PREPARING", 5), at);
  expect(screen.getAllByRole("heading", { name: "Preparing" })).toHaveLength(2);
  expect(screen.getAllByText("Checked 5:50 pm")).toHaveLength(2);
  opened[0].send(later("DELIVERED", 14), "2026-12-22T12:29:00Z");
  expect(screen.getAllByRole("heading", { name: "Delivered" })).toHaveLength(2);
  expect(screen.getAllByText("Checked 5:59 pm")).toHaveLength(2);
});

it("keeps an order's card in the chat after the next message, still following the order", async () => {
  const opened = streams();
  const chat = mount({ tracking: true });
  opened[0].open();
  chat.answer(
    ordered,
    (r) =>
      sse(r, [["text_delta", { text: "Soon." }], done("completed")]).response,
  );
  say("order it");
  await heading("Order placed");
  say("when will it come?");
  await screen.findByText("Soon.");
  expect(cards()).toHaveLength(1);
  opened[0].send(later("OUT_FOR_DELIVERY", 9), at);
  expect(
    within(cards()[0] as HTMLElement).getByRole("heading", {
      name: "Out for delivery",
    }),
  ).toBeTruthy();
});

it("adds no card for a snapshot, of an order in the chat or of any other", async () => {
  const opened = streams();
  const chat = mount({ tracking: true });
  opened[0].open();
  opened[0].send({ ...order, order_id: "placed-before" }, at);
  expect(cards()).toHaveLength(0);
  chat.answer(ordered);
  say("order it");
  await heading("Order placed");
  opened[0].send(order, at);
  opened[0].send(later("ACCEPTED", 3), at);
  opened[0].send({ ...later("DELIVERED", 9), order_id: "placed-before" }, at);
  expect(cards()).toHaveLength(1);
  expect(await heading("Accepted")).toBeTruthy();
});

it("marks the cards and reads their orders again while the stream is down", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  const opened = streams();
  const chat = mount({ tracking: true });
  opened[0].open();
  chat.answer(ordered);
  chat.request.mockImplementation(async () => ({
    order: later("ACCEPTED", 3),
    events: [],
  }));
  say("order it");
  await heading("Order placed");
  opened[0].send(order, at);
  expect(screen.getByText("Checked 5:50 pm")).toBeTruthy();
  // While the stream is live nothing is read.
  await act(async () => vi.advanceTimersByTime(60_000));
  expect(chat.request).not.toHaveBeenCalled();
  opened[0].fail();
  expect(screen.getByText("Not live · checked 5:50 pm")).toBeTruthy();
  // The order is read at once, and its card takes what was read.
  await heading("Accepted");
  expect(chat.request).toHaveBeenCalledWith("/orders/" + order.order_id);
  expect(screen.getByText(/^Not live · checked /)).toBeTruthy();
  // Then every 30 seconds, until the order has ended.
  chat.request.mockClear();
  chat.request.mockImplementation(async () => ({
    order: later("DELIVERED", 14),
    events: [],
  }));
  await act(async () => vi.advanceTimersByTime(30_000));
  await heading("Delivered");
  expect(chat.request).toHaveBeenCalledTimes(1);
  await act(async () => vi.advanceTimersByTime(60_000));
  expect(chat.request).toHaveBeenCalledTimes(1);
  // The stream was tried again. When it opens the mark goes.
  expect(opened.length).toBeGreaterThan(1);
  expect(opened.at(-1)!.closed).toBe(false);
  opened.at(-1)!.open();
  expect(screen.queryByText(/Not live/)).toBeNull();
  expect(screen.getByText(/^Checked /)).toBeTruthy();
});

it("puts a change made in the chat on every card of the order, though nothing else can be read", async () => {
  const opened = streams();
  const chat = mount({ tracking: true });
  opened[0].fail();
  chat.request.mockRejectedValue(new TypeError("offline"));
  chat.answer(
    ordered,
    (r) =>
      sse(r, [
        ["order_updated", { order: later("CANCELLED", 2) }],
        done("completed"),
      ]).response,
  );
  say("order it");
  await heading("Order placed");
  say("cancel it");
  await waitFor(() =>
    expect(
      screen.getAllByRole("heading", { name: "Order cancelled" }),
    ).toHaveLength(2),
  );
  expect(screen.getAllByText(/^Not live · checked /)).toHaveLength(2);
});

it("leaves the cards as they are, and opens no stream, with tracking off", async () => {
  const opened = streams();
  const chat = mount();
  chat.answer(ordered);
  say("order it");
  await heading("Order placed");
  expect(screen.queryByText(/checked/i)).toBeNull();
  expect(opened).toHaveLength(0);
  expect(chat.request).not.toHaveBeenCalled();
});

it("opens no order stream when the session has tracking off", async () => {
  const opened = streams();
  vi.spyOn(Api.prototype, "session").mockResolvedValue(signedIn({}));
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile" ? profile : cart,
  );
  render(createElement(Page));
  await screen.findByLabelText("Message Genie");
  expect(opened).toHaveLength(0);
});

it("takes the navbar's mark and the chat's cards from one order stream", async () => {
  const opened = streams();
  vi.spyOn(Api.prototype, "session").mockResolvedValue(
    signedIn({ tracking: true }),
  );
  // No list of orders can be read here, so a mark can only come from the stream.
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile" ? profile : cart,
  );
  vi.spyOn(Api.prototype, "send").mockImplementation(async (...args) =>
    ordered(args[2] as TurnRequest),
  );
  render(createElement(Page));
  await screen.findByLabelText("Message Genie");
  // The stream opens in an effect of the workspace, which can run after the field shows.
  await waitFor(() =>
    expect(opened.map((s) => s.url)).toEqual(["/api/orders/events"]),
  );
  expect(screen.queryByRole("status", { name: /arriving/ })).toBeNull();
  opened[0].open();
  opened[0].send(later("PREPARING", 5), at);
  expect(
    await screen.findByRole("status", { name: "1 order arriving" }),
  ).toBeTruthy();
  // The same feed reaches the cards in the chat.
  say("order it");
  await heading("Preparing");
  opened[0].send(later("DELIVERED", 14), at);
  await waitFor(() =>
    expect(screen.queryByRole("status", { name: /arriving/ })).toBeNull(),
  );
  expect(await heading("Delivered")).toBeTruthy();
});

it("closes the order stream when the person signs out", async () => {
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  const opened = streams();
  vi.spyOn(Api.prototype, "session")
    .mockResolvedValueOnce(signedIn({ tracking: true }))
    .mockResolvedValue({
      ...signedIn({}),
      authenticated: false,
      actor_id: null,
      profile_complete: false,
    });
  vi.spyOn(Api.prototype, "request").mockImplementation(async (path) =>
    path === "/profile" ? profile : cart,
  );
  render(createElement(Page));
  fireEvent.click(await screen.findByRole("button", { name: /^Profile/ }));
  opened[0].open();
  fireEvent.click(await screen.findByText("Sign out"));
  await waitFor(() => expect(opened[0].closed).toBe(true));
  expect(await screen.findByLabelText("Email")).toBeTruthy();
  expect(opened).toHaveLength(1);
});
