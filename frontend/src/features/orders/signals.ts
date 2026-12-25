import { useEffect, useState } from "react";
import type { Api } from "@/lib/api";
import type { ListOrdersResult, Order } from "@/lib/generated/contracts";
import { reportOrders } from "../mascot";

const ARRIVING = new Set([
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
]);
// Statuses move on the server, so what is not streamed is read again.
export const EVERY = 30_000;
type Status = Pick<Order, "order_id" | "status">;
const count = (all: Status[], later: Status[]) => ({
  arriving: all.filter((o) => ARRIVING.has(o.status)).length,
  booked: later.filter((o) => o.status === "SCHEDULED").length,
});

// What the navbar marks: orders on their way, and bookings that wait for their time.
// `key` changes when this page placed or cancelled something, to read at once.
// `feed` is the order feed's orders while its stream is open: then nothing more is read.
export function useOrderSignals(api: Api, key: unknown, feed?: Status[]) {
  const [signals, setSignals] = useState({ arriving: 0, booked: 0 });
  // The first read says what is already there, to the marks and to the mascot. The feed
  // is taken only after it: a stream that opens sends its orders one by one.
  const [begun, setBegun] = useState(false);
  const fed = begun ? feed : undefined;
  // The feed's orders are the marks. When its stream stops, they stay until a read
  // replaces them.
  const [seen, setSeen] = useState<Status[]>();
  if (fed !== seen) {
    setSeen(fed);
    if (fed) setSignals(count(fed, fed));
  }
  const reading = !fed;
  useEffect(() => {
    if (!reading) return;
    let live = true;
    async function read() {
      try {
        const [all, later] = await Promise.all([
          api.request<ListOrdersResult>("/orders"),
          api.request<ListOrdersResult>("/orders?scheduled=true"),
        ]);
        if (!live) return;
        reportOrders(all.orders);
        setSignals(count(all.orders, later.orders));
      } catch {
        // A failed read keeps the last marks. The next one puts them right.
      } finally {
        if (live) setBegun(true);
      }
    }
    void read();
    // Nobody sees the marks of a hidden tab. A read that comes due then waits until
    // the tab is seen again.
    let waiting = false;
    function due() {
      waiting = document.hidden;
      if (!waiting) void read();
    }
    function seen() {
      if (waiting) due();
    }
    const timer = setInterval(due, EVERY);
    document.addEventListener("visibilitychange", seen);
    return () => {
      live = false;
      clearInterval(timer);
      document.removeEventListener("visibilitychange", seen);
    };
  }, [api, key, reading]);
  useEffect(() => {
    if (fed) reportOrders(fed);
  }, [fed]);
  return signals;
}
