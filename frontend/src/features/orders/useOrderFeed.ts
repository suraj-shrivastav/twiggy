import { useCallback, useEffect, useMemo, useState } from "react";
import type { Api } from "@/lib/api";
import type {
  Order,
  OrderSnapshot,
  TrackOrderResult,
} from "@/lib/generated/contracts";
import { EVERY } from "./signals";

export type OrderFeed = {
  // The newest state known of each order, by its ID.
  snapshots: ReadonlyMap<string, OrderSnapshot>;
  // The stream is open. While it is not, what is shown may be out of date.
  live: boolean;
  // An order as the page learned it another way: from a turn, or from a read.
  take: (order: Order) => void;
};
// A stream that failed is opened again after this long, then after twice as long each
// time it fails again, up to the longest wait.
const RETRY = 5_000;
const LONGEST = 60_000;
// Nothing more happens to an order in these statuses.
export const ended = (order: Order) =>
  order.status === "DELIVERED" || order.status === "CANCELLED";

// One stream of the person's orders for the whole page (prd.md, "Live streamed updates").
// With tracking off there is no feed, and no stream is opened.
export function useOrderFeed(
  api: Api,
  enabled: boolean,
): OrderFeed | undefined {
  const [snapshots, setSnapshots] = useState<OrderFeed["snapshots"]>(
    () => new Map(),
  );
  const [live, setLive] = useState(false);
  const keep = useCallback(
    ({ order, verified_at }: OrderSnapshot) =>
      setSnapshots((held) => {
        const last = held.get(order.order_id)?.order;
        // A reply that arrives late never puts an order back.
        return last &&
          Date.parse(last.updated_at) > Date.parse(order.updated_at)
          ? held
          : new Map(held).set(order.order_id, { order, verified_at });
      }),
    [],
  );
  const take = useCallback(
    (order: Order) => keep({ order, verified_at: new Date().toISOString() }),
    [keep],
  );
  useEffect(() => {
    if (!enabled) return;
    let source: EventSource | undefined;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let wait = RETRY;
    function open() {
      // The same origin as the API, so the browser sends the session cookie.
      const stream = new EventSource("/api/orders/events");
      source = stream;
      stream.onopen = () => {
        wait = RETRY;
        setLive(true);
      };
      stream.addEventListener("order_snapshot", (e) =>
        keep(JSON.parse(e.data)),
      );
      // Whatever the failure, the stream is closed and opened again later.
      stream.onerror = () => {
        stream.close();
        setLive(false);
        if (api.signal.aborted) return;
        timer = setTimeout(open, wait);
        wait = Math.min(wait * 2, LONGEST);
      };
    }
    function close() {
      clearTimeout(timer);
      source?.close();
    }
    open();
    // Signing out ends the session, and the stream with it.
    api.signal.addEventListener("abort", close);
    return () => {
      api.signal.removeEventListener("abort", close);
      close();
    };
  }, [api, enabled, keep]);
  return useMemo(
    () => (enabled ? { snapshots, live, take } : undefined),
    [enabled, snapshots, live, take],
  );
}

// The stream is down, so the cards would go stale: each order shown that has not ended is
// read again, as often as the navbar's marks are.
export function useReread(
  api: Api,
  feed: OrderFeed | undefined,
  shown: string[],
) {
  const take = feed?.take;
  const waiting =
    feed && !feed.live
      ? [...new Set(shown)].filter((id) => {
          const known = feed.snapshots.get(id);
          return !known || !ended(known.order);
        })
      : [];
  const key = JSON.stringify(waiting);
  useEffect(() => {
    const ids: string[] = JSON.parse(key);
    if (!take || !ids.length) return;
    let current = true;
    const read = () =>
      ids.forEach((id) =>
        api.request<TrackOrderResult>("/orders/" + encodeURIComponent(id)).then(
          (result) => current && take(result.order),
          // A failed read leaves the card as it is. The next one puts it right.
          () => {},
        ),
      );
    read();
    const timer = setInterval(read, EVERY);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [api, take, key]);
}
