import { useImperativeHandle, useEffect, useRef, useState } from "react";
import { Api, Failure, message } from "@/lib/api";
import type {
  Cart,
  Memory,
  ProfileView,
  ReviewRequired,
  ReplacementRequired,
  TurnRequest,
  StreamEvent,
  Order,
  Dish,
  Restaurant,
  TrackOrderResult,
} from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { Composer } from "./Composer";
import { usualStarter } from "./greeting";
import { hush, speak } from "../voice/speak";
import { Transcript, type Exchange } from "./Transcript";
import { Receipt } from "../checkout/Receipt";
import type { CheckoutControl, CheckoutState } from "../checkout/useCheckout";
import {
  activeReview,
  approves,
  turn,
  validOffer,
  type Input,
} from "../checkout/approval";
import { streamTurn, recover } from "./stream";
import { useReread, type OrderFeed } from "../orders/useOrderFeed";
import { MascotDock } from "../mascot";
import { note } from "../catalogue/restaurants";
type Props = {
  api: Api;
  cart: Cart;
  profile: ProfileView;
  name?: string;
  disabled: boolean;
  refresh: () => Promise<Cart | undefined>;
  apply: (cart: Cart) => Cart | undefined;
  choose: (r: Restaurant, d: Dish) => void;
  lock: (busy: boolean) => void;
  control: React.Ref<CheckoutControl>; // The cart panel's commands arrive here.
  checkout: (state: CheckoutState) => void; // Told what the cart panel must draw.
  voice?: boolean;
  speech?: boolean; // The server reads replies aloud.
  ordered?: () => void; // An order was placed, booked or cancelled here.
  track: (id: string) => void; // Opens that order in Orders.
  memory?: boolean; // The server remembers what this person usually orders.
  feed?: OrderFeed; // The newest state of each order, for every order card here.
};
type Phase =
  "idle" | "submitting" | "streaming" | "reconciling" | "pending" | "terminal";
// A new turn repeats the words; a request the server never saw is sent unchanged.
// `replaces` is the attempt a new turn repeats: its bubble gives way to the new one.
type Retry = { input: Input; replaces: string } | { request: TurnRequest };
const FAILED = "Genie could not complete that request.";
// What was on screen when a turn was sent, to put back if the server never ran it.
type Shown = { review?: ReviewRequired; offer?: ReplacementRequired };
// Only words and review requests can be asked again. Answers to a card cannot.
function again(request: TurnRequest): Retry | undefined {
  const { action, text } = request;
  const replaces = request.turn_id;
  if (!action) return { input: text!, replaces };
  if (action.kind === "review" || action.kind === "refresh_review")
    return { input: action, replaces };
}
const refusal = (events: StreamEvent[]) =>
  events.find((e) => e.type === "error")?.payload.error.message ?? FAILED;
export function Conversation({
  api,
  cart,
  profile,
  name,
  disabled,
  refresh,
  apply,
  choose,
  lock,
  control,
  checkout,
  voice,
  speech,
  ordered,
  track,
  memory,
  feed,
}: Props) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [history, setHistory] = useState<Exchange[]>([]);
  const [remembered, setRemembered] = useState<Memory>();
  const empty = !history.length;
  const [review, setReview] = useState<ReviewRequired>();
  const [offer, setOffer] = useState<ReplacementRequired>();
  const [receipt, setReceipt] = useState<Order>();
  const [error, setError] = useState("");
  const [now, setNow] = useState(0);
  const [retry, setRetry] = useState<Retry>();
  const [recheck, setRecheck] = useState(false);
  // The review that a quiet turn is reading again, after a cart change.
  const [rereading, setRereading] = useState<ReviewRequired>();
  const sentFrom = useRef(cart);
  const shown = useRef<Shown>({});
  const pending = useRef<TurnRequest | undefined>(undefined);
  const conversation = useRef<string | undefined>(undefined);
  useEffect(() => {
    if (receipt) ordered?.();
  }, [receipt, ordered]);
  const scroll = useRef<HTMLDivElement>(null),
    follow = useRef(true);
  const blocked = disabled || !["idle", "terminal"].includes(phase);
  const working =
    (phase === "submitting" || phase === "streaming") && !rereading;
  const visible =
    review && activeReview(review, cart, now) ? review : undefined;
  // The offer names only an ID. The cards shown in this conversation have the name.
  function known(id: string) {
    const card = history
      .flatMap((x) => x.events)
      .flatMap((e) => (e.type === "recommendations" ? e.payload.cards : []))
      .find((c) => c.restaurant.restaurant_id === id);
    return (
      card?.restaurant.name ?? (cart.restaurant_id === id ? name : undefined)
    );
  }
  const restaurantName = (id: string) => known(id) ?? "the other restaurant";
  // While the feed's stream is down, the orders on the cards here are read again.
  useReread(api, feed, [
    ...history
      .flatMap((x) => x.events)
      .flatMap((e) =>
        e.type === "order_updated" ? [e.payload.order.order_id] : [],
      ),
    ...(receipt ? [receipt.order_id] : []),
  ]);
  useEffect(() => {
    if (!memory || !empty) return;
    // Without it the chat only lacks one starter.
    api.request<Memory>("/memory").then(setRemembered, () => {});
  }, [api, memory, empty]);
  // Signing out or leaving the chat stops the voice.
  useEffect(() => hush, []);
  useEffect(() => {
    if (!review && !offer) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [review, offer]);
  useEffect(() => {
    const el = scroll.current;
    if (el && follow.current) el.scrollTop = el.scrollHeight;
  }, [history, review, offer, receipt, phase]);
  function finish() {
    pending.current = undefined;
    setRereading(undefined);
    setPhase("terminal");
    lock(false);
  }
  function restore() {
    setNow(Date.now());
    setReview(shown.current.review);
    setOffer(shown.current.offer);
  }
  // What the person can safely do after a turn that ran and did not succeed.
  function failed(
    request: TurnRequest,
    latest: Cart,
    reason = "",
    ordered = false,
  ) {
    const before = sentFrom.current;
    const say = (next: string) =>
      setError([reason, next].filter(Boolean).join(" "));
    if (approves(request)) {
      setRecheck(true);
      say("Check Orders before confirming again.");
    } else if (ordered)
      say("An order changed. Check Orders before asking again.");
    else if (
      latest.cart_id !== before.cart_id ||
      latest.cart_version !== before.cart_version
    )
      say("Your cart changed. Check it before asking again.");
    else {
      setError(reason);
      setRetry(again(request));
    }
  }
  async function reconcile(request: TurnRequest) {
    setPhase("reconciling");
    try {
      const status = await recover(api, request, api.signal);
      if (!status) {
        setError("Genie did not receive that request.");
        // An approval is only ever given with its card on screen.
        if (approves(request) || (request.action && !again(request))) restore();
        else setRetry({ request });
        finish();
        return;
      }
      conversation.current = status.conversation_id;
      if (status.order) {
        const result = await api.request<TrackOrderResult>(
          "/orders/" + encodeURIComponent(status.order.order_id),
        );
        setReceipt(result.order);
        feed?.take(result.order);
      }
      const latest = await refresh();
      if (!latest) throw Error("No cart");
      setNow(Date.now());
      if (status.review) setReview(status.review);
      if (status.state === "failed" && !status.order)
        failed(request, latest, status.error?.message ?? FAILED);
      else if (!status.review && !status.order)
        setError(
          status.recovery === "fresh_review_required"
            ? "That review is no longer current. Request a fresh one."
            : "The connection dropped and the reply was lost. Your cart is current.",
        );
      finish();
    } catch {
      if (!api.signal.aborted) setPhase("pending");
    }
  }
  // The server refused the turn before running it.
  function rejected(request: TurnRequest, e: Failure) {
    if (e.status === 404) {
      conversation.current = undefined;
      request.conversation_id = undefined;
    }
    setError(
      e.error.code === "CART_CONFLICT"
        ? "Genie is still working on your last request. Try again shortly."
        : e.status === 404
          ? "That conversation has ended."
          : message(e),
    );
    restore();
    if (!approves(request)) setRetry(again(request));
    finish();
  }
  async function send(
    input: Input,
    same?: TurnRequest,
    spoken = false,
    replaces?: string,
    // A quiet turn runs like any other and leaves no line in the chat.
    quiet = false,
  ) {
    if (pending.current || disabled || document.hidden) return;
    const current =
      visible && activeReview(visible, cart, Date.now()) ? visible : undefined;
    if (!same && typeof input !== "string") {
      if ((input.kind === "approve" || input.kind === "decline") && !current)
        return;
      if (
        input.kind === "confirm_replacement" &&
        (!offer || !validOffer(offer, cart, Date.now()))
      )
        return;
    }
    const request = same ?? turn(conversation.current, input, current);
    pending.current = request;
    hush();
    if (!same) {
      sentFrom.current = cart;
      shown.current = { review: current, offer };
    }
    lock(true);
    setPhase("submitting");
    setError("");
    setRetry(undefined);
    setRecheck(false);
    setReceipt(undefined);
    setReview(undefined);
    setOffer(undefined);
    setRereading(quiet ? review : undefined);
    if (!quiet) {
      follow.current = true;
      setHistory((prev) => [
        ...prev.filter((x) => x.id !== request.turn_id && x.id !== replaces),
        { id: request.turn_id, text: request.text ?? undefined, events: [] },
      ]);
    }
    const events: StreamEvent[] = [];
    // A repeated turn replays a stored outcome, so its cart is read again.
    let reread = !!same;
    // Text arrives in many small pieces. They are drawn once a frame.
    let frame = 0;
    const draw = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      if (quiet) return;
      setHistory((prev) => [
        ...prev.slice(0, -1),
        { ...prev[prev.length - 1], events: [...events] },
      ]);
    };
    try {
      await streamTurn(api, request, (e) => {
        if (api.signal.aborted || pending.current !== request) return;
        conversation.current = e.conversation_id;
        request.conversation_id = e.conversation_id;
        events.push(e);
        setPhase("streaming");
        if (e.type !== "text_delta") draw();
        else frame ||= requestAnimationFrame(draw);
        if (e.type === "recommendations")
          for (const card of e.payload.cards) note(api, card.restaurant);
        if (e.type === "cart_updated" && !apply(e.payload.cart)) reread = true;
        // What a turn did to an order reaches every card of that order at once.
        if (e.type === "order_updated") feed?.take(e.payload.order);
      });
      const last = events.at(-1);
      // Only a spoken turn is answered aloud.
      if (spoken && speech && !api.signal.aborted)
        speak(
          events
            .map((e) => (e.type === "text_delta" ? e.payload.text : ""))
            .join(""),
          api,
        );
      const problem = events.some((e) => e.type === "error");
      const clean =
        last?.type === "done" && last.payload.state === "completed" && !problem;
      // The events of a clean turn carried every cart change. Anything else reads it.
      const latest = clean && !reread ? cart : await refresh();
      if (!latest) throw Error("Missing cart");
      if (clean) {
        const result = events.findLast((e) =>
          [
            "review_required",
            "replacement_required",
            "order_updated",
            "cart_updated",
          ].includes(e.type),
        );
        setNow(Date.now());
        if (result?.type === "review_required") {
          // The review is only valid beside the cart it priced.
          if (!apply(result.payload.cart) && !(await refresh()))
            throw Error("Missing cart");
          setReview(result.payload);
        }
        if (result?.type === "replacement_required") setOffer(result.payload);
        if (events.some((e) => e.type === "order_updated")) ordered?.();
      } else if (same && problem) {
        // The first copy may still be running. Ask what became of the turn.
        await reconcile(request);
        return;
      } else
        failed(
          request,
          latest,
          // The chat draws the error of a turn it shows. A quiet turn has no place there.
          problem ? (quiet ? refusal(events) : "") : FAILED,
          events.some((e) => e.type === "order_updated"),
        );
      finish();
    } catch (e) {
      if (api.signal.aborted) return;
      if (frame) draw();
      if (e instanceof Failure && e.status < 500) {
        if (e.status !== 401) rejected(request, e);
        return;
      }
      await reconcile(request);
    }
  }
  // A review is of one exact cart. When the person changes the cart, the review
  // follows it: read again while the cart can be ordered, closed when it cannot.
  const moved =
    !!review && JSON.stringify(cart) !== JSON.stringify(review.cart);
  const orderable =
    !!cart.items.length &&
    !cart.blockers.length &&
    cart.total_paise <= cart.max_total_paise;
  if (moved && !blocked && !orderable) setReview(undefined);
  const following = !!review && moved && orderable;
  // The review being replaced, from the cart change until its reading ends.
  const previous = following ? review : rereading;
  const followed = useRef("");
  useEffect(() => {
    if (!following || blocked || document.hidden) return;
    const key = cart.cart_id + ":" + cart.cart_version;
    // One reading for each state of the cart, so a refusal cannot loop.
    if (followed.current === key) return;
    followed.current = key;
    void send(
      {
        kind: "refresh_review",
        cart_id: cart.cart_id,
        ...(review.order_at ? { order_at: review.order_at } : {}),
      },
      undefined,
      false,
      undefined,
      true,
    );
  });
  // The last review ran out of time and nothing replaced it.
  const expired = !!review && !visible && !moved;
  // The review is drawn in the cart panel. Every command comes back through `send`,
  // so an approval still needs the review that is on screen.
  useImperativeHandle(control, () => ({
    open: () => void send({ kind: "review", cart_id: cart.cart_id }),
    approve: () => void send({ kind: "approve" }),
    decline: () => void send({ kind: "decline" }),
    schedule(at) {
      if (visible)
        void send({
          kind: "refresh_review",
          cart_id: visible.cart.cart_id,
          order_at: at,
        });
    },
  }));
  useEffect(() => {
    checkout({
      review: visible,
      updating: !!previous,
      previous,
      expired,
      busy: blocked,
    });
  }, [checkout, visible, previous, expired, blocked]);
  return (
    <>
      <div
        className="scroll stack"
        ref={scroll}
        onScroll={(e) => {
          const el = e.currentTarget;
          follow.current =
            el.scrollHeight - el.scrollTop - el.clientHeight < 64;
        }}
      >
        {empty && (
          <div className="hero">
            <p className="where">{profile.city} · Orders here are simulated</p>
            <h1>What are you craving today?</h1>
            <p>
              Tell Genie what you feel like. It searches menus, respects your
              diet and budget, and waits for your approval before any order.
            </p>
          </div>
        )}
        <Transcript
          history={history}
          active={working}
          choices={{ cart, disabled: blocked, choose }}
          nameOf={known}
          track={track}
          feed={feed}
        />
        {error && <p role="alert">{error}</p>}
        {working && (
          <p role="status" className="working">
            <span className="dots" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
            Genie is working. This can take up to a minute…
          </p>
        )}
        {retry && (
          <Button
            variant="outline"
            disabled={blocked}
            onClick={() =>
              "request" in retry
                ? void send(retry.request.text!, retry.request)
                : void send(retry.input, undefined, false, retry.replaces)
            }
          >
            Try again
          </Button>
        )}
        {recheck && !!cart.items.length && !cart.blockers.length && (
          <Button
            variant="outline"
            disabled={blocked}
            onClick={() =>
              void send({ kind: "refresh_review", cart_id: cart.cart_id })
            }
          >
            Refresh review
          </Button>
        )}
        {phase === "reconciling" && (
          <p role="status">Checking your last request and cart…</p>
        )}
        {phase === "pending" && (
          <>
            <p role="alert">
              The last result is uncertain. Changes are paused.
            </p>
            <Button
              onClick={() => {
                if (pending.current) void reconcile(pending.current);
              }}
            >
              Check status
            </Button>
          </>
        )}
        {receipt && (
          <Receipt
            order={receipt}
            name={known(receipt.restaurant_id)}
            track={track}
            feed={feed}
          />
        )}
        {offer && validOffer(offer, cart, now) && (
          <section className="stack">
            <p>
              Your cart has dishes from {name ?? "another restaurant"}. Clear it
              to order from {restaurantName(offer.restaurant_id)}? Then tell
              Genie the dishes again.
            </p>
            <Button
              disabled={blocked}
              onClick={() =>
                send({
                  kind: "confirm_replacement",
                  cart_id: offer.cart_id,
                  expected_cart_version: offer.expected_cart_version,
                  restaurant_id: offer.restaurant_id,
                  offer_ref: offer.offer_ref,
                })
              }
            >
              Clear cart
            </Button>
            <Button
              variant="ghost"
              disabled={blocked}
              onClick={() => setOffer(undefined)}
            >
              Keep my cart
            </Button>
          </section>
        )}
      </div>
      <Composer
        send={(text, spoken) => void send(text, undefined, spoken)}
        disabled={blocked}
        starters={empty}
        usual={remembered && usualStarter(remembered)}
        voice={voice ? api : undefined}
      />
      <MascotDock
        cart={cart}
        history={history}
        busy={working}
        approval={!!visible || (!!offer && validOffer(offer, cart, now))}
        trouble={!!error || phase === "pending" || expired}
        offline={disabled || phase === "reconciling"}
        order={receipt}
      />
    </>
  );
}
