import { useImperativeHandle, useEffect, useRef, useState } from "react";
import { Api, Failure, message } from "@/lib/api";
import type {
  Cart,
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
import { Transcript, type Exchange } from "./Transcript";
import { Receipt, ReviewCard } from "../checkout/ReviewCard";
import {
  activeReview,
  turn,
  validOffer,
  type Input,
} from "../checkout/approval";
import { streamTurn, recover } from "./stream";
type Props = {
  api: Api;
  cart: Cart;
  profile: ProfileView;
  name?: string;
  disabled: boolean;
  refresh: () => Promise<Cart | undefined>;
  choose: (r: Restaurant, d: Dish) => void;
  lock: (busy: boolean) => void;
  reviewControl: React.Ref<() => void>;
};
type Phase =
  "idle" | "submitting" | "streaming" | "reconciling" | "pending" | "terminal";
export function Conversation({
  api,
  cart,
  profile,
  name,
  disabled,
  refresh,
  choose,
  lock,
  reviewControl,
}: Props) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [history, setHistory] = useState<Exchange[]>([]);
  const [review, setReview] = useState<ReviewRequired>();
  const [offer, setOffer] = useState<ReplacementRequired>();
  const [receipt, setReceipt] = useState<Order>();
  const [error, setError] = useState("");
  const [now, setNow] = useState(0);
  const pending = useRef<TurnRequest | undefined>(undefined);
  const conversation = useRef<string | undefined>(undefined);
  const scroll = useRef<HTMLDivElement>(null),
    follow = useRef(true);
  const blocked = disabled || !["idle", "terminal"].includes(phase);
  const visible =
    review && activeReview(review, cart, now) ? review : undefined;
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
    setPhase("terminal");
    lock(false);
  }
  async function reconcile(request: TurnRequest) {
    setPhase("reconciling");
    try {
      const status = await recover(api, request, api.signal);
      conversation.current = status.conversation_id;
      if (status.order) {
        const result = await api.request<TrackOrderResult>(
          "/orders/" + encodeURIComponent(status.order.order_id),
        );
        setReceipt(result.order);
      }
      if (!(await refresh())) throw Error("No cart");
      setError(
        status.error?.message ??
          (status.review || status.recovery === "fresh_review_required"
            ? "Request a fresh review before confirming."
            : ""),
      );
      finish();
    } catch {
      if (!api.signal.aborted) setPhase("pending");
    }
  }
  async function send(input: Input) {
    if (pending.current || disabled || document.hidden) return;
    const current =
      visible && activeReview(visible, cart, Date.now()) ? visible : undefined;
    if (typeof input !== "string") {
      if ((input.kind === "approve" || input.kind === "decline") && !current)
        return;
      if (
        input.kind === "confirm_replacement" &&
        (!offer || !validOffer(offer, cart, Date.now()))
      )
        return;
    }
    const request = turn(conversation.current, input, current);
    pending.current = request;
    lock(true);
    setPhase("submitting");
    setError("");
    setReceipt(undefined);
    setReview(undefined);
    setOffer(undefined);
    follow.current = true;
    setHistory((prev) => [
      ...prev,
      { id: request.turn_id, text: request.text ?? undefined, events: [] },
    ]);
    const events: StreamEvent[] = [];
    try {
      await streamTurn(api, request, (e) => {
        if (api.signal.aborted || pending.current !== request) return;
        conversation.current = e.conversation_id;
        request.conversation_id = e.conversation_id;
        events.push(e);
        setPhase("streaming");
        setHistory((prev) => [
          ...prev.slice(0, -1),
          { ...prev[prev.length - 1], events: [...events] },
        ]);
      });
      const latest = await refresh();
      if (!latest) throw Error("Missing cart");
      const last = events.at(-1);
      if (
        last?.type === "done" &&
        last.payload.state === "completed" &&
        !events.some((e) => e.type === "error")
      ) {
        const result = events.findLast((e) =>
          [
            "review_required",
            "replacement_required",
            "order_updated",
            "cart_updated",
          ].includes(e.type),
        );
        setNow(Date.now());
        if (result?.type === "review_required") setReview(result.payload);
        if (result?.type === "replacement_required") setOffer(result.payload);
      } else if (!events.some((e) => e.type === "error"))
        setError("Genie could not complete that request.");
      finish();
    } catch (e) {
      if (api.signal.aborted) return;
      if (e instanceof Failure && [400, 422, 429].includes(e.status)) {
        setError(message(e));
        finish();
        return;
      }
      await reconcile(request);
    }
  }
  useImperativeHandle(reviewControl, () => () => {
    void send({ kind: "review", cart_id: cart.cart_id });
  });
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
        {!history.length && <h1>What are you craving today?</h1>}
        <Transcript
          history={history}
          choices={{ cart, disabled: blocked, choose }}
        />
        {error && <p role="alert">{error}</p>}
        {phase === "submitting" && <p role="status">Waiting for Genie…</p>}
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
        {receipt && <Receipt order={receipt} />}
        {visible ? (
          <ReviewCard
            review={visible}
            profile={profile}
            name={name}
            disabled={blocked}
            approve={() => send({ kind: "approve" })}
            decline={() => send({ kind: "decline" })}
            edit={() => setReview(undefined)}
          />
        ) : (
          review && (
            <>
              <p role="alert">This review has expired or changed.</p>
              <Button
                disabled={
                  blocked || !cart.items.length || !!cart.blockers.length
                }
                onClick={() =>
                  send({ kind: "refresh_review", cart_id: cart.cart_id })
                }
              >
                Refresh review
              </Button>
            </>
          )
        )}
        {offer && validOffer(offer, cart, now) && (
          <section className="stack">
            <p>
              Replace all items from {name ?? cart.restaurant_id} with the
              selection from {offer.restaurant_id}?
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
              Replace cart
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
      <Composer send={send} disabled={blocked} starters={!history.length} />
    </>
  );
}
