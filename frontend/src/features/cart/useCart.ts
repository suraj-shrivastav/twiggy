import { useCallback, useEffect, useRef, useState } from "react";
import type { Cart } from "@/lib/generated/contracts";
import { Api, Failure, message } from "@/lib/api";
import { onComeback } from "@/lib/comeback";
import { accept, expected, type Write } from "./state";

// `first` is a cart request the caller already started, used for the first read only.
export function useCart(api: Api, first?: Promise<Cart>) {
  const [cart, setCart] = useState<Cart>(),
    [busy, setBusy] = useState(true),
    [stale, setStale] = useState(true);
  const [status, setStatus] = useState(""),
    [error, setError] = useState("");
  const seq = useRef(0),
    writing = useRef(false),
    current = useRef<Cart | undefined>(undefined);
  const preload = useRef(first),
    good = useRef(false),
    quiet = useRef(-1);
  const [retry, setRetry] = useState<Write>();
  // While a write runs: the cart it should leave, drawn in place of the cart.
  const [pending, setPending] = useState<Cart>();
  // Takes a cart the server just sent. Returns nothing when it is older than the one held.
  const apply = useCallback((next: Cart) => {
    const old = current.current;
    if (
      writing.current ||
      (old && old.cart_id === next.cart_id && !accept(old, next))
    )
      return;
    // A read already on its way may be older than this.
    seq.current++;
    if (!old || JSON.stringify(old) !== JSON.stringify(next)) {
      current.current = next;
      setCart(next);
    }
    good.current = true;
    setStale(false);
    setError("");
    setBusy(false);
    return next;
  }, []);
  // A background read leaves the controls usable while a current cart is on screen.
  const refresh = useCallback(
    async (background = false) => {
      if (writing.current) return;
      const id = ++seq.current;
      if (background) quiet.current = id;
      if (!background || !good.current) setBusy(true);
      try {
        const started = preload.current;
        preload.current = undefined;
        const next = await (started ?? api.request<Cart>("/cart"));
        if (seq.current !== id) return;
        const old = current.current;
        if (old && old.cart_id === next.cart_id && !accept(old, next))
          throw Error("Older revision");
        if (!old || JSON.stringify(old) !== JSON.stringify(next)) {
          current.current = next;
          setCart(next);
          if (old) setStatus("Cart refreshed. Check the updated total.");
        }
        good.current = true;
        setStale(false);
        setError("");
        return next;
      } catch (e) {
        if (seq.current === id) {
          good.current = false;
          setStale(true);
          setError(message(e));
        }
      } finally {
        if (quiet.current === id) quiet.current = -1;
        if (id === seq.current) setBusy(false);
      }
    },
    [api],
  );
  useEffect(() => {
    // Returning to the tab fires several events. One read answers them all.
    const sync = () => {
      if (document.hidden || quiet.current === seq.current) return;
      void refresh(true);
    };
    function offline() {
      seq.current++;
      good.current = false;
      setBusy(false);
      setStale(true);
      setError("Offline. Reconnect to check your cart.");
    }
    const active = seq;
    const initial = window.setTimeout(sync, 0);
    const stop = onComeback(sync);
    window.addEventListener("offline", offline);
    return () => {
      clearTimeout(initial);
      active.current++;
      stop();
      window.removeEventListener("offline", offline);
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
    setPending(expected(cart, op));
    let problem = "",
      uncertain = false,
      returned: Cart | undefined;
    try {
      returned = await api.request<Cart>(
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
      setPending(undefined); // Refused or lost: the cart from before comes back.
    } finally {
      writing.current = false;
    }
    if (api.signal.aborted) return setPending(undefined);
    setRetry(uncertain ? op : undefined);
    // A first write that succeeded returns the cart it made. A repeated one may
    // return a stored answer, so that and every failure reads the cart again.
    const latest =
      (!problem && op !== retry && returned?.cart_id && apply(returned)) ||
      (await refresh());
    setPending(undefined); // Held until here, so the server's cart takes its place.
    if (problem) setError(problem);
    if (latest && !problem) setStatus("Cart updated.");
  }
  return {
    cart,
    pending,
    refresh,
    apply,
    write,
    busy,
    stale,
    disabled: busy || stale || !!retry,
    error,
    status,
    retry,
  };
}
