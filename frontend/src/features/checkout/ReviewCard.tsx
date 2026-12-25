import { useState } from "react";
import { CalendarClock, Clock, MapPin } from "lucide-react";
import type {
  ProfileView,
  ReviewRequired,
  Order,
} from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { Constraints } from "../cart/CartPanel";
export const localTime = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    timeStyle: "medium",
    dateStyle: "medium",
  }) + " IST";
export function Receipt({ order }: { order: Order }) {
  return (
    <section className="quote stack" role="status">
      <h2>Simulated order · {order.status.replaceAll("_", " ")}</h2>
      <p>
        Order {order.order_id} · {inr(order.total_paise)}
      </p>
      <small>{localTime(order.updated_at)}</small>
    </section>
  );
}
const MINUTE = 60_000;
export function ReviewCard({
  review: r,
  profile,
  name,
  disabled,
  approve,
  decline,
  edit,
  schedule,
}: {
  review: ReviewRequired;
  profile: ProfileView;
  name?: string;
  disabled: boolean;
  approve: () => void;
  decline: () => void;
  edit: () => void;
  // Asks for a new review at that time, or for now with null. Absent: scheduling is off.
  schedule?: (at: string | null) => void;
}) {
  const [when, setWhen] = useState("");
  const [late, setLate] = useState(false);
  const [picking, setPicking] = useState(false);
  function setTime() {
    const ahead = new Date(when).getTime() - Date.now();
    const fits = ahead >= MINUTE && ahead <= 7 * 24 * 60 * MINUTE;
    setLate(!fits);
    if (fits) schedule?.(new Date(when).toISOString());
  }
  const { address: a, cart: c, delivery_window: w } = r;
  const high = r.step === "high_value";
  return (
    <section className="quote stack" aria-label="Order review">
      <div className="row">
        <h2>
          {high ? "Confirm " + inr(c.total_paise) + " again" : "Review order"}
        </h2>
        {schedule && !high && (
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
        Expires {localTime(r.expires_at)}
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
      {schedule && !high && picking && (
        <div className="row">
          <label>
            Order time
            <input
              type="datetime-local"
              value={when}
              disabled={disabled}
              onChange={(e) => setWhen(e.target.value)}
            />
          </label>
          <Button
            variant="outline"
            disabled={disabled || !when}
            onClick={setTime}
          >
            Set time
          </Button>
          {r.order_at && (
            <Button
              variant="ghost"
              disabled={disabled}
              onClick={() => schedule(null)}
            >
              Order now instead
            </Button>
          )}
        </div>
      )}
      {late && <p role="alert">Choose a time after now and within 7 days.</p>}
      <h3>{name ?? c.restaurant_id}</h3>
      {c.items.map((i) => (
        <div className="row" key={i.dish_id}>
          <span>
            {i.quantity} × {i.name}
          </span>
          <b>{inr(i.line_total_paise)}</b>
        </div>
      ))}
      <div className="row">
        Subtotal<b>{inr(c.subtotal_paise)}</b>
      </div>
      <div className="row">
        Fees<b>{inr(c.fees_paise)}</b>
      </div>
      <div className="row">
        <h3>Total</h3>
        <b>{inr(c.total_paise)}</b>
      </div>
      <div>
        <strong className="cluster">
          <MapPin />
          Deliver to {a.label}
        </strong>
        <p>
          {a.street}, {a.locality}, {a.city}
        </p>
      </div>
      <p>
        {c.eta_minutes == null
          ? "ETA unavailable"
          : c.eta_minutes + " min estimate"}
      </p>
      {w && (
        <p>
          {localTime(w.start)} – {localTime(w.end)}
        </p>
      )}
      <Constraints cart={c} profile={profile} />
      {high && (
        <p role="status">
          This order exceeds ₹2,000. It has not been placed. Confirm the full
          amount again to proceed.
        </p>
      )}
      <Button disabled={disabled} onClick={approve}>
        {high
          ? "Confirm again"
          : r.order_at
            ? "Schedule order"
            : "Confirm order"}{" "}
        · {inr(c.total_paise)}
      </Button>
      <div className="row">
        <Button disabled={disabled} variant="ghost" onClick={edit}>
          Edit cart
        </Button>
        <Button disabled={disabled} variant="ghost" onClick={decline}>
          Decline
        </Button>
      </div>
    </section>
  );
}
