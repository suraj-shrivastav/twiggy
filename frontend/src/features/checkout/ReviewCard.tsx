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
import { SchedulePicker } from "./SchedulePicker";
export const localTime = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    timeStyle: "medium",
    dateStyle: "medium",
  }) + " IST";
const clock = (s: string) =>
  new Date(s).toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "numeric",
    minute: "2-digit",
  });
const HEADINGS: Partial<Record<Order["status"], string>> = {
  PLACED: "Order placed",
  SCHEDULED: "Order scheduled",
  CANCELLED: "Order cancelled",
};
// What the person needs after approving: what, when and how much. The order's ID and its
// later steps are in Orders.
export function Receipt({
  order,
  name,
  track,
}: {
  order: Order;
  name?: string;
  track: (id: string) => void;
}) {
  const w = order.delivery_window;
  return (
    <section className="quote stack receipt" role="status">
      <h2>
        {HEADINGS[order.status] ??
          "Order " + order.status.replaceAll("_", " ").toLowerCase()}
      </h2>
      <p>
        {order.items.map((i) => `${i.quantity} × ${i.name}`).join(", ")}
        {name && " · " + name}
      </p>
      <div className="row">
        <span>
          {order.status === "SCHEDULED" && order.scheduled_for
            ? "Will be ordered " + localTime(order.scheduled_for)
            : w && order.status !== "CANCELLED"
              ? `Arriving ${clock(w.start)} – ${clock(w.end)}`
              : ""}
        </span>
        <b>{inr(order.total_paise)}</b>
      </div>
      <div className="row">
        <small>Simulated · no payment taken</small>
        <Button variant="ghost" onClick={() => track(order.order_id)}>
          Track order
        </Button>
      </div>
    </section>
  );
}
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
  const [picking, setPicking] = useState(false);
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
      {schedule && picking && (
        <SchedulePicker
          booked={!!r.order_at}
          disabled={disabled}
          schedule={schedule}
          close={() => setPicking(false)}
        />
      )}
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
