import type { Order } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { labels } from "../orders/Orders";
import { ended, type OrderFeed } from "../orders/useOrderFeed";
export const localTime = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    timeStyle: "medium",
    dateStyle: "medium",
  }) + " IST";
export const clock = (s: string) =>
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
// timeline are in Orders. With a feed the card follows the order: it shows the feed's
// newest state of it and when that was checked.
export function Receipt({
  order: given,
  name,
  track,
  feed,
}: {
  order: Order;
  name?: string;
  track: (id: string) => void;
  feed?: OrderFeed;
}) {
  const snapshot = feed?.snapshots.get(given.order_id);
  const order = snapshot?.order ?? given;
  const w = order.delivery_window;
  return (
    <section className="quote stack receipt" role="status">
      <h2>{HEADINGS[order.status] ?? labels[order.status]}</h2>
      {snapshot && (
        <small>
          {(feed?.live ? "Checked " : "Not live · checked ") +
            clock(snapshot.verified_at)}
        </small>
      )}
      <p>
        {order.items.map((i) => `${i.quantity} × ${i.name}`).join(", ")}
        {name && " · " + name}
      </p>
      <div className="row">
        <span>
          {order.status === "SCHEDULED" && order.scheduled_for
            ? "Will be ordered " + localTime(order.scheduled_for)
            : w && !ended(order)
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
