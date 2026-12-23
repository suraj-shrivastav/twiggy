import { useCallback, useEffect, useRef, useState } from "react";
import type { Cart } from "@/lib/generated/contracts";
import { Api, Failure, message } from "@/lib/api";
import { accept, type Write } from "./state";

export function useCart(api: Api) {
  const [cart, setCart] = useState<Cart>(),
    [busy, setBusy] = useState(true),
    [stale, setStale] = useState(true);
  const [status, setStatus] = useState(""),
    [error, setError] = useState("");
  const seq = useRef(0),
    writing = useRef(false),
    current = useRef<Cart | undefined>(undefined);
  const [retry, setRetry] = useState<Write>();
  const refresh = useCallback(async () => {
    if (writing.current) return;
    const id = ++seq.current;
    setBusy(true);
    try {
      const next = await api.request<Cart>("/cart");
      if (seq.current !== id) return;
      const old = current.current;
      if (old && old.cart_id === next.cart_id && !accept(old, next))
        throw Error("Older revision");
      if (!old || JSON.stringify(old) !== JSON.stringify(next)) {
        current.current = next;
        setCart(next);
        if (old) setStatus("Cart refreshed. Check the updated total.");
      }
      setStale(false);
      setError("");
      return next;
    } catch (e) {
      if (seq.current === id) {
        setStale(true);
        setError(message(e));
      }
    } finally {
      if (id === seq.current) setBusy(false);
    }
  }, [api]);
  useEffect(() => {
    const sync = () => {
      if (!document.hidden) void refresh();
    };
    function offline() {
      seq.current++;
      setBusy(false);
      setStale(true);
      setError("Offline. Reconnect to check your cart.");
    }
    const active = seq;
    const initial = window.setTimeout(sync, 0);
    window.addEventListener("online", sync);
    window.addEventListener("offline", offline);
    window.addEventListener("pageshow", sync);
    document.addEventListener("visibilitychange", sync);
    return () => {
      clearTimeout(initial);
      active.current++;
      window.removeEventListener("online", sync);
      window.removeEventListener("offline", offline);
      window.removeEventListener("pageshow", sync);
      document.removeEventListener("visibilitychange", sync);
    };
  }, [refresh]);
  async function write(op: Write) {
    if (
      writing.current ||
      busy ||
      stale ||
      !cart ||
      current.current !== cart ||
      (retry && op !== retry)
    )
      return;
    seq.current++;
    writing.current = true;
    setBusy(true);
    setError("");
    setStatus("");
    let problem = "",
      uncertain = false;
    try {
      await api.request<Cart>(
        op.path,
        op.method,
        op.body,
        "headers" in op ? op.headers : undefined,
      );
    } catch (e) {
      uncertain = !(e instanceof Failure) || e.status >= 500;
      problem = uncertain
        ? "Connection interrupted. Checking the cart before retrying."
        : message(e);
    } finally {
      writing.current = false;
    }
    if (api.signal.aborted) return;
    setRetry(uncertain ? op : undefined);
    const latest = await refresh();
    if (problem) setError(problem);
    if (latest && !problem) setStatus("Cart updated.");
  }
  return {
    cart,
    refresh,
    write,
    busy,
    stale,
    disabled: busy || stale || !!retry,
    error,
    status,
    retry,
  };
}
