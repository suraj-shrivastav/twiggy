import type { Order } from "@/lib/generated/contracts";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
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
