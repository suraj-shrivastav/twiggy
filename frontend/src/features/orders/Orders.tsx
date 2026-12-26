import { useCallback, useEffect, useState, useRef } from "react";
import { ArrowRight, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Api, Failure, message } from "@/lib/api";
import type {
  CancelBody,
  CancelOrderResult,
  ListOrdersResult,
  OrderStatus,
  TrackOrderResult,
} from "@/lib/generated/contracts";
import { inr } from "@/lib/money";
import { keep, recall } from "@/lib/keep";
import { reportOrder } from "../mascot";

export const labels: Record<OrderStatus, string> = {
  PLACED: "Placed",
  ACCEPTED: "Accepted",
  PREPARING: "Preparing",
  OUT_FOR_DELIVERY: "Out for delivery",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
  SCHEDULED: "Scheduled",
  ACTION_REQUIRED: "Action required",
};
const time = (value: string) =>
  new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
const offlineMessage = "Offline. Order information may be out of date.";
// Why a booking was not placed at its time.
const reasons: Record<string, string> = {
  price_changed: "the price changed",
  dish_unavailable: "a dish is no longer available",
  allergen_blocked: "a dish conflicts with your allergens",
  diet_blocked: "a dish conflicts with your diet",
  restaurant_closed: "the restaurant was closed",
  address_changed: "your delivery address changed",
  budget_exceeded: "the total went over your budget",
  eta_exceeded: "delivery would take longer than you allowed",
  missed: "its time was missed",
};
type Props = {
  api: Api;
  initialId: string;
  scheduled?: boolean;
  // The list's own action, shown beside its heading line.
  action?: React.ReactNode;
};

export function Orders({ api, initialId, scheduled, action }: Props) {
  const [id, select] = useState(initialId);
  function open(next: string) {
    const url = new URL(location.href);
    if (next) url.searchParams.set("order", next);
    else url.searchParams.delete("order");
    history.replaceState(null, "", url);
    select(next);
  }
  if (id === "." || id === "..")
    return (
      <>
        <p role="alert">This order is unavailable.</p>
        <Button onClick={() => open("")}>All orders</Button>
      </>
    );
  return id ? (
    <OrderDetail key={id} api={api} id={id} back={() => open("")} />
  ) : (
    <History api={api} open={open} scheduled={scheduled} action={action} />
  );
}

function History({
  api,
  open,
  scheduled,
  action,
}: {
  api: Api;
  open: (id: string) => void;
  scheduled?: boolean;
  action?: React.ReactNode;
}) {
  const path = scheduled ? "/orders?scheduled=true" : "/orders";
  const [page, setPage] = useState(() => recall<ListOrdersResult>(api, path));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const seq = useRef(0);
  const load = useCallback(
    async (cursor?: string) => {
      const run = ++seq.current;
      setBusy(true);
      setError("");
      try {
        const next = await api.request<ListOrdersResult>(
          path +
            (cursor
              ? (scheduled ? "&" : "?") + "cursor=" + encodeURIComponent(cursor)
              : ""),
        );
        if (run !== seq.current) return;
        if (!cursor) keep(api, path, next);
        setPage((previous) =>
          cursor && previous
            ? { ...next, orders: [...previous.orders, ...next.orders] }
            : next,
        );
      } catch (e) {
        if (run !== seq.current) return;
        if (e instanceof Failure && [401, 403, 404].includes(e.status)) {
          keep(api, path);
          setPage(undefined);
        }
        setError(message(e));
      } finally {
        if (run === seq.current) setBusy(false);
      }
    },
    [api, path, scheduled],
  );
  useEffect(() => {
    const refresh = () => void load();
    const offline = () => {
      seq.current++;
      setError(offlineMessage);
      setBusy(false);
    };
    const pending = seq;
    const timer = window.setTimeout(refresh, 0);
    window.addEventListener("online", refresh);
    window.addEventListener("offline", offline);
    return () => {
      pending.current++;
      clearTimeout(timer);
      window.removeEventListener("online", refresh);
      window.removeEventListener("offline", offline);
    };
  }, [load]);
  return (
    <div className="stack">
      <div className="toolbar">
        <p className="meta">
          {scheduled
            ? "Each order is placed at its time only if nothing you approved has changed."
            : "Simulated orders · Newest first"}
        </p>
        {/* Bookings change only by the person's own action, and are read on opening. */}
        {scheduled ? (
          action
        ) : (
          <Button
            variant="outline"
            aria-label="Refresh orders"
            disabled={busy}
            onClick={() => load()}
          >
            <RefreshCw />
            Refresh
          </Button>
        )}
      </div>
      {/* Read out, not shown: a line that comes and goes would move the list. */}
      {busy && (
        <p role="status" className="sr-only">
          Checking orders…
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {!busy && page?.orders.length === 0 && (
        <p className="nothing">
          {scheduled
            ? "Nothing is scheduled. To schedule an order, press “Schedule” on the order review in your cart."
            : "No orders yet."}
        </p>
      )}
      <div className="history">
        {page?.orders.map((o) => (
          <article className="order-card" key={o.order_id}>
            <div className="row">
              <h3>{o.restaurant_name}</h3>
              <b>{inr(o.total_paise)}</b>
            </div>
            <div className="order-when">
              <span className="status" data-status={o.status}>
                {labels[o.status]}
              </span>
              {o.placed_at ? (
                <small>Placed {time(o.placed_at)}</small>
              ) : (
                o.scheduled_for && (
                  <small>
                    {o.status === "ACTION_REQUIRED"
                      ? "Was due "
                      : "Will be ordered "}
                    {time(o.scheduled_for)}
                  </small>
                )
              )}
            </div>
            <div className="row order-foot">
              <small title={o.order_id}>#{o.order_id.slice(0, 8)}</small>
              <Button
                variant="ghost"
                aria-label={"View order " + o.order_id}
                onClick={() => open(o.order_id)}
              >
                <span>View order</span>
                <ArrowRight />
              </Button>
            </div>
          </article>
        ))}
      </div>
      {page?.next_cursor && (
        <Button disabled={busy} onClick={() => load(page.next_cursor!)}>
          Older orders
        </Button>
      )}
    </div>
  );
}

function OrderDetail({
  api,
  id,
  back,
}: {
  api: Api;
  id: string;
  back: () => void;
}) {
  const path = "/orders/" + encodeURIComponent(id);
  const [snapshot, setSnapshot] = useState(() =>
    recall<TrackOrderResult>(api, path),
  );
  const [busy, setBusy] = useState(true);
  const [warning, setWarning] = useState("");
  const [stale, setStale] = useState(true);
  const [confirm, setConfirm] = useState(false);
  const attempt = useRef<CancelBody | null>(null);
  const seq = useRef(0);
  const writing = useRef(false);
  const refresh = useCallback(
    async (problem = "") => {
      if (writing.current) return;
      const run = ++seq.current;
      setBusy(true);
      setConfirm(false);
      try {
        const next = await api.request<TrackOrderResult>(path);
        if (run !== seq.current) return;
        if (next.order.order_id !== id) throw new Error("Order mismatch");
        keep(api, path, next);
        setSnapshot(next);
        reportOrder(next.order);
        setStale(false);
        setWarning(next.order.status === "CANCELLED" ? "" : problem);
      } catch (e) {
        if (run !== seq.current) return;
        if (e instanceof Failure && [401, 403, 404].includes(e.status)) {
          keep(api, path);
          setSnapshot(undefined);
        }
        setStale(true);
        setWarning([problem, message(e)].filter(Boolean).join(" "));
      } finally {
        if (run === seq.current) setBusy(false);
      }
    },
    [api, id, path],
  );
  useEffect(() => {
    const check = () => void refresh();
    const offline = () => {
      seq.current++;
      setStale(true);
      setConfirm(false);
      setBusy(writing.current);
      setWarning(offlineMessage);
    };
    const pending = seq;
    const timer = window.setTimeout(check, 0);
    window.addEventListener("online", check);
    window.addEventListener("offline", offline);
    return () => {
      pending.current++;
      clearTimeout(timer);
      window.removeEventListener("online", check);
      window.removeEventListener("offline", offline);
    };
  }, [refresh]);
  const order = snapshot?.order;
  async function cancel() {
    if (!order?.can_cancel || !confirm || busy || writing.current || stale)
      return;
    writing.current = true;
    setBusy(true);
    setConfirm(false);
    setWarning("");
    attempt.current ??= { idempotency_key: crypto.randomUUID() };
    let problem = "";
    try {
      const result = await api.request<CancelOrderResult>(
        path + "/cancel",
        "POST",
        attempt.current,
      );
      if (result.order.order_id !== id || result.order.status !== "CANCELLED")
        throw new Error("Unconfirmed");
      setSnapshot({
        order: result.order,
        events: [
          ...(snapshot?.events ?? []),
          { status: "CANCELLED", at: result.order.updated_at },
        ],
      });
      reportOrder(result.order);
      setStale(false);
      setBusy(false);
      return;
    } catch (e) {
      problem =
        e instanceof Failure
          ? message(e)
          : "Cancellation could not be confirmed. Check the latest status before retrying.";
    } finally {
      writing.current = false;
    }
    if (!api.signal.aborted) await refresh(problem);
  }
  return (
    <div className="stack order">
      <Button variant="ghost" onClick={back}>
        All orders
      </Button>
      <h3>Order {id}</h3>
      <small>Simulated delivery · Times shown in your local time</small>
      {/* Read out, not shown: a line that comes and goes would move the list. */}
      {busy && (
        <p role="status" className="sr-only">
          Checking order…
        </p>
      )}
      {warning && <p role="alert">{warning}</p>}
      {order && (
        <>
          <section className="line" aria-live="polite">
            <h3>{labels[order.status]}</h3>
            <small>
              {stale ? "Last known status" : "Status updated"} ·{" "}
              {time(order.updated_at)}
            </small>
            {order.status === "SCHEDULED" && order.scheduled_for && (
              <p>Will be ordered {time(order.scheduled_for)}</p>
            )}
            {order.status === "ACTION_REQUIRED" && (
              <p role="alert">
                Not placed:{" "}
                {reasons[snapshot.events.at(-1)?.reason ?? ""] ??
                  "something you approved changed"}
                . Cancel it and order again.
              </p>
            )}
            {order.delivery_window &&
              !["CANCELLED", "DELIVERED", "ACTION_REQUIRED"].includes(
                order.status,
              ) && (
                <p>
                  Estimated delivery {time(order.delivery_window.start)} –{" "}
                  {time(order.delivery_window.end)}
                </p>
              )}
          </section>
          {order.items.map((item) => (
            <div key={item.dish_id} className="row">
              <span>
                {item.quantity} × {item.name}
              </span>
              <b>{inr(item.line_total_paise)}</b>
            </div>
          ))}
          <div className="row">
            <strong>Total</strong>
            <b>{inr(order.total_paise)}</b>
          </div>
          {!!snapshot.events.length && (
            <ol aria-label="Order timeline" className="line timeline">
              {snapshot.events.map((event) => (
                <li key={event.status + event.at}>
                  {labels[event.status]} · {time(event.at)}
                </li>
              ))}
            </ol>
          )}
        </>
      )}
      <Button disabled={busy} variant="outline" onClick={() => refresh()}>
        Refresh status
      </Button>
      {order?.can_cancel &&
        !stale &&
        !busy &&
        (confirm ? (
          <section className="line">
            <p>
              Cancel order {id} for {inr(order.total_paise)}?
            </p>
            <Button variant="destructive" onClick={cancel}>
              Confirm cancellation
            </Button>
            <Button variant="ghost" onClick={() => setConfirm(false)}>
              Keep order
            </Button>
          </section>
        ) : (
          <Button variant="ghost" onClick={() => setConfirm(true)}>
            Cancel order
          </Button>
        ))}
    </div>
  );
}
