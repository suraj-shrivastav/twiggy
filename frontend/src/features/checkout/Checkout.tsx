import { useEffect, useRef, useState } from "react";
import { CalendarClock, Clock, MapPin } from "lucide-react";
import type { Cart, ReviewRequired } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { clock } from "./Receipt";
import { SchedulePicker } from "./SchedulePicker";
import type { CheckoutControl } from "./useCheckout";

const day = (s: string) =>
  new Date(s).toLocaleDateString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
  });
// The review of the cart, drawn under the cart's own dishes and requirements.
export function Checkout({
  review: r,
  cart: c,
  actions,
  disabled: off,
  scheduling,
  updating,
}: {
  review: ReviewRequired;
  cart: Cart; // The cart on screen. The amounts are its own, also while a review is read again.
  actions: CheckoutControl;
  disabled: boolean;
  scheduling?: boolean; // The order time can be chosen.
  updating?: boolean; // The review is being replaced: everything is locked.
}) {
  const [picking, setPicking] = useState(false);
  const { address: a, delivery_window: w } = r;
  const disabled = off || !!updating;
  const high = r.step === "high_value";
  const timed = scheduling && !high;
  // It opens at the foot of the cart, which may be below the fold.
  const section = useRef<HTMLElement>(null);
  useEffect(() => {
    section.current?.scrollIntoView?.({ block: "nearest" });
  }, []);
  return (
    <section className="checkout stack" aria-label="Order review" ref={section}>
      <div className="row">
        <h2>
          {high ? "Confirm " + inr(c.total_paise) + " again" : "Review order"}
        </h2>
        {timed && (
          <Button
            variant="outline"
            disabled={disabled}
            aria-expanded={picking}
            onClick={() => setPicking(!picking)}
          >
            <CalendarClock />
            Schedule
          </Button>
        )}
      </div>
      {updating ? (
        <p className="cluster" role="status">
          Updating your review…
        </p>
      ) : (
        <p className="cluster text-warning">
          <Clock />
          Expires {clock(r.expires_at)}
        </p>
      )}
      <strong className="simulation">
        Simulated order · No payment required
      </strong>
      {/* Always one line, so the section keeps its height when a time is set. */}
      <strong className="cluster">
        <CalendarClock />
        {r.order_at
          ? `Will be ordered ${day(r.order_at)}, ${clock(r.order_at)}`
          : "Ordered as soon as you confirm"}
      </strong>
      {timed && picking && (
        <SchedulePicker
          booked={!!r.order_at}
          disabled={disabled}
          schedule={actions.schedule}
          close={() => setPicking(false)}
        />
      )}
      <div className="row meta">
        Subtotal<span>{inr(c.subtotal_paise)}</span>
      </div>
      <div className="row meta">
        Fees<span>{inr(c.fees_paise)}</span>
      </div>
      <div className="row">
        <h2>Total</h2>
        <strong className="total">{inr(c.total_paise)}</strong>
      </div>
      <div>
        <strong className="cluster">
          <MapPin />
          Deliver to {a.label}
        </strong>
        <p className="meta">
          {a.street}, {a.locality}, {a.city}
        </p>
      </div>
      <p className="meta">
        {c.eta_minutes == null
          ? "ETA unavailable"
          : c.eta_minutes + " min estimate"}
        {w &&
          ` · Arriving ${day(w.start)}, ${clock(w.start)} – ${clock(w.end)}`}
      </p>
      {high && (
        <p role="status">
          This order exceeds ₹2,000. It has not been placed. Confirm the full
          amount again to proceed.
        </p>
      )}
      <Button className="cta" disabled={disabled} onClick={actions.approve}>
        {high
          ? "Confirm again"
          : r.order_at
            ? "Schedule order"
            : "Confirm order"}{" "}
        · {inr(c.total_paise)}
      </Button>
      <Button disabled={disabled} variant="ghost" onClick={actions.decline}>
        Decline
      </Button>
    </section>
  );
}
