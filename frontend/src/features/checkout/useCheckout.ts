import { useCallback, useMemo, useRef, useState } from "react";
import type { ReviewRequired } from "../../lib/generated/contracts";

export type CheckoutState = {
  review?: ReviewRequired; // Set only while the review is valid for the cart on screen.
  updating: boolean; // The review is being read again after a cart change.
  // While updating: the review being replaced. It is drawn locked, so the checkout
  // keeps its place; nothing can be approved against it.
  previous?: ReviewRequired;
  expired: boolean; // The last review ran out of time and nothing replaced it.
  busy: boolean; // A turn is running; the buttons are off.
};
export type CheckoutControl = {
  open: () => void; // Ask for a review of the cart.
  approve: () => void;
  decline: () => void;
  schedule: (at: string | null) => void; // A new review at that time, or for now.
};
const same = (a: CheckoutState, b: CheckoutState) =>
  a.updating === b.updating &&
  a.expired === b.expired &&
  a.busy === b.busy &&
  a.review?.display_ref === b.review?.display_ref &&
  a.review?.expires_at === b.review?.expires_at &&
  a.previous?.display_ref === b.previous?.display_ref;
// The one link between the chat, which owns the review, and the cart panel, which draws it.
export function useCheckout() {
  const [state, setState] = useState<CheckoutState>({
    updating: false,
    expired: false,
    busy: false,
  });
  const control = useRef<CheckoutControl | null>(null);
  const report = useCallback(
    (next: CheckoutState) => setState((old) => (same(old, next) ? old : next)),
    [],
  );
  const actions = useMemo<CheckoutControl>(
    () => ({
      open: () => control.current?.open(),
      approve: () => control.current?.approve(),
      decline: () => control.current?.decline(),
      schedule: (at) => control.current?.schedule(at),
    }),
    [],
  );
  return { state, report, control, actions };
}
