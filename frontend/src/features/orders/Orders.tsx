import { useCallback, useEffect, useState, useRef } from "react";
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

const labels: Record<OrderStatus, string> = {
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
type Props = { api: Api; initialId: string };

export function Orders({ api, initialId }: Props) {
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
    <History api={api} open={open} />
  );
}

function History({ api, open }: { api: Api; open: (id: string) => void }) {
  const [page, setPage] = useState(() =>
    recall<ListOrdersResult>(api, "/orders"),
  );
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
          "/orders" + (cursor ? "?cursor=" + encodeURIComponent(cursor) : ""),
        );
        if (run !== seq.current) return;
        if (!cursor) keep(api, "/orders", next);
        setPage((previous) =>
          cursor && previous
            ? { ...next, orders: [...previous.orders, ...next.orders] }
            : next,
        );
      } catch (e) {
        if (run !== seq.current) return;
        if (e instanceof Failure && [401, 403, 404].includes(e.status)) {
          keep(api, "/orders");
          setPage(undefined);
        }
        setError(message(e));
      } finally {
        if (run === seq.current) setBusy(false);
      }
    },
    [api],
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
      <p className="meta">Simulated orders · Newest first</p>
      <Button variant="outline" disabled={busy} onClick={() => load()}>
        Refresh orders
      </Button>
      {busy && <p role="status">Checking orders…</p>}
      {error && <p role="alert">{error}</p>}
      {!busy && page?.orders.length === 0 && <p>No orders yet.</p>}
      {page?.orders.map((o) => (
        <article className="line" key={o.order_id}>
          <h3>{o.restaurant_name}</h3>
          <small>{o.order_id}</small>
          <div className="row">
            <strong>{labels[o.status]}</strong>
            <b>{inr(o.total_paise)}</b>
          </div>
          {o.placed_at ? (
            <small>Placed {time(o.placed_at)}</small>
          ) : (
            o.scheduled_for && (
              <small>Scheduled for {time(o.scheduled_for)}</small>
            )
          )}
          <Button
            variant="outline"
            aria-label={"View order " + o.order_id}
            onClick={() => open(o.order_id)}
          >
            View order
          </Button>
        </article>
      ))}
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
    <div className="stack">
      <Button variant="ghost" onClick={back}>
        All orders
      </Button>
      <h3>Order {id}</h3>
      <small>Simulated delivery · Times shown in your local time</small>
      {busy && <p role="status">Checking order…</p>}
      {warning && <p role="alert">{warning}</p>}
      {order && (
        <>
          <section className="line" aria-live="polite">
            <h3>{labels[order.status]}</h3>
            <small>
              {stale ? "Last known status" : "Status updated"} ·{" "}
              {time(order.updated_at)}
            </small>
            {order.delivery_window &&
              !["CANCELLED", "DELIVERED"].includes(order.status) && (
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
