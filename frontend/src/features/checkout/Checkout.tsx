import { useState } from "react";
import { CalendarClock, Clock, MapPin } from "lucide-react";
import type { ReviewRequired } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { clock, localTime } from "./Receipt";
import { SchedulePicker } from "./SchedulePicker";
import type { CheckoutControl } from "./useCheckout";

// The review of the cart, drawn under the cart's own dishes and requirements.
export function Checkout({
  review: r,
  actions,
  disabled,
  scheduling,
}: {
  review: ReviewRequired;
  actions: CheckoutControl;
  disabled: boolean;
  scheduling?: boolean; // The order time can be chosen.
}) {
  const [picking, setPicking] = useState(false);
  const { address: a, cart: c, delivery_window: w } = r;
  const high = r.step === "high_value";
  const timed = scheduling && !high;
  return (
    <section className="checkout stack" aria-label="Order review">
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
            {r.order_at ? "Change time" : "Schedule"}
          </Button>
        )}
      </div>
      <p className="cluster text-warning">
        <Clock />
        Expires {clock(r.expires_at)}
      </p>
      <strong className="simulation">
        Simulated order · No payment required
      </strong>
      {r.order_at && (
        <strong className="cluster">
          <CalendarClock />
          Will be ordered {localTime(r.order_at)}
        </strong>
      )}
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
        {w && (
          <>
            <br />
            {localTime(w.start)} – {localTime(w.end)}
          </>
        )}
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
