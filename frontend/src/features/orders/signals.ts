import { useEffect, useState } from "react";
import type { Api } from "@/lib/api";
import type { ListOrdersResult } from "@/lib/generated/contracts";
import { reportOrders } from "../mascot";

const ARRIVING = new Set([
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
]);
const EVERY = 30_000; // Statuses move on the server, so the marks are read again.

// What the navbar marks: orders on their way, and bookings that wait for their time.
// `key` changes when this page placed or cancelled something, to read at once.
export function useOrderSignals(api: Api, key: unknown) {
  const [signals, setSignals] = useState({ arriving: 0, booked: 0 });
  useEffect(() => {
    let live = true;
    async function read() {
      try {
        const [all, later] = await Promise.all([
          api.request<ListOrdersResult>("/orders"),
          api.request<ListOrdersResult>("/orders?scheduled=true"),
        ]);
        if (!live) return;
        reportOrders(all.orders);
        setSignals({
          arriving: all.orders.filter((o) => ARRIVING.has(o.status)).length,
          booked: later.orders.filter((o) => o.status === "SCHEDULED").length,
        });
      } catch {
        // A failed read keeps the last marks. The next one puts them right.
      }
    }
    void read();
    const timer = setInterval(read, EVERY);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, [api, key]);
  return signals;
}
