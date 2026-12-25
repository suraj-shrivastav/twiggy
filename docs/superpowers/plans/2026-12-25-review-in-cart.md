# Review In The Cart Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The order review leaves the chat and lives in the cart panel, so the cart is the one place that shows and approves an order, and the chat holds only the talk with Genie.

**Architecture:** The server flow does not change: a review is still asked for, refreshed, approved and declined as actions on `POST /api/chat/turns`, and still arrives as a `review_required` event. `Conversation` keeps owning turns and the review's state. It reports that state up through one callback and takes commands through one handle. `Workspace` passes both to `CartPanel`, whose footer becomes the checkout while a review is open. Nothing is rendered twice and no state is copied.

**Tech Stack:** Next.js 16, React, TypeScript, Vitest with Testing Library, FastAPI (one reply sentence), plain CSS.

**Spec:** the owner's request of 25 December 2026: "the order card ... shouldn't show in the genie chat panel, the cart is there to hold that ... the genie panel is just to chat and perform actions via genie".

## Global Constraints

- Work on a new branch `feat/review-in-cart` cut from `main` after the branch `fix/stage-look` is merged. Never on `main`.
- An order is placed only on an approval tied to the review on screen: `approve` is sent with the review's `display_ref`, as now (`turn()` in `features/checkout/approval.ts`). This rule is not loosened anywhere.
- A review counts as on screen only while `activeReview(review, cart, now)` is true. The cart panel shows the checkout only then.
- The second approval above ₹2,000 (`step: "high_value"`), the replacement offer, the expiry clock and the recovery after a lost connection keep their present behaviour.
- The label "Simulated order · No payment required" stays on the checkout.
- No endpoint, event or contract type changes. `backend/contracts/openapi.json` stays as it is.
- Each task: failing test first, then code, then `npm run lint`, `npm run typecheck`, `npm test`; backend task: `uv run pytest tests/genie -q -p no:cacheprovider`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`.
- Commit and push only when the owner says so. No AI attribution in commits or PR text. Author `suraj-shrivastav`.

## The flow after this plan

1. The person presses "Review order" in the cart, or tells Genie "order it".
2. `Conversation` sends the action `review` (or Genie calls its review tool). The server answers with `review_required`.
3. `Conversation` holds the review and reports `{ review, busy }` up. The cart panel's footer turns into the checkout: expiry, the simulated label, subtotal, fees, total, address, arrival window, "Schedule", "Confirm order", "Decline". The dishes above it keep their quantity buttons.
4. Genie says one line in the chat: the dishes, the total, and that the person can say "confirm" or press "Confirm order" in the cart.
5. The person changes a quantity: the cart is saved, the review is read again without a new line in the chat, and the footer shows "Updating your review…" meanwhile.
6. The person presses "Confirm order" (or says "confirm"): the action `approve` goes out with the review's reference. Above ₹2,000 the footer asks a second time.
7. The order is placed: the footer returns to the plain total, and the chat shows the "Order placed" card with "Track order".
8. The review runs out of time: the footer returns to the plain total with the note "The last review expired." and the button "Review order".

On a phone the cart is a sheet. "Review order" inside the sheet keeps the sheet open, so the checkout appears where the person is. When Genie opens a review from the chat, the bar button under the chat reads "Review order · ₹456" and opens the sheet.

## File Structure

- `frontend/src/features/checkout/useCheckout.ts` (new): the wiring in one place. `useCheckout()` returns `{ state, report, control, actions }`. `Workspace` uses it; the tests use it too, so they test the real wiring.
- `frontend/src/features/checkout/Checkout.tsx` (new): the checkout section drawn in the cart footer. Takes the review and the actions. Replaces `ReviewCard`.
- `frontend/src/features/checkout/ReviewCard.tsx`: `ReviewCard` is deleted. `Receipt` stays and the file is renamed `Receipt.tsx`.
- `frontend/src/features/chat/Conversation.tsx`: no review card and no expiry alert in the scroll; reports the review; exposes the handle; a quiet turn for the re-read.
- `frontend/src/features/cart/CartPanel.tsx`: footer shows `Checkout` when given one.
- `frontend/src/features/Workspace.tsx`: uses `useCheckout`, passes state and actions to `CartPanel`, summary text for the phone bar.
- `frontend/src/components/Shell.tsx`: the bar button takes its label from `summary` only (no change expected beyond the text passed in).
- `backend/app/genie/replies.py`: the review sentence names the cart button.
- Tests: `frontend/tests/chat.test.ts`, `review.test.ts`, `schedule.test.ts`, `receipt.test.ts`, new `checkout.test.ts`; `backend/tests/genie/test_replies.py`.

## Interfaces (used by every task)

```ts
// features/checkout/useCheckout.ts
export type CheckoutState = {
  review?: ReviewRequired; // Set only while the review is valid for the cart on screen.
  updating: boolean;       // The review is being read again after a cart change.
  expired: boolean;        // The last review ran out of time and nothing replaced it.
  busy: boolean;           // A turn is running; the buttons are off.
};
export type CheckoutControl = {
  open: () => void;                       // Ask for a review of the cart.
  approve: () => void;
  decline: () => void;
  schedule: (at: string | null) => void;  // A new review at that time, or for now.
};
export function useCheckout(): {
  state: CheckoutState;
  report: (next: CheckoutState) => void;      // Given to Conversation.
  control: React.RefObject<CheckoutControl | null>; // Given to Conversation.
  actions: CheckoutControl;                   // Given to CartPanel; each calls control.current.
};
```

`Conversation` props: `reviewControl` becomes `control: React.Ref<CheckoutControl>`, and `checkout: (state: CheckoutState) => void` is added.

---

### Task 1: The wiring hook

**Files:** create `src/features/checkout/useCheckout.ts`, `tests/checkout.test.ts`.

- [x] Test: `report` with the same values twice causes one state change (compare the four fields; the review by `display_ref` and `expires_at`). `actions.approve()` calls `control.current.approve`; with no control set it does nothing and does not throw.
- [x] Code: `useState<CheckoutState>` with all fields off, `useRef<CheckoutControl>(null)`, `report` wrapped in `useCallback` that keeps the old object when nothing changed, `actions` built once with `useMemo`.

### Task 2: Conversation reports the review and takes commands

**Files:** `src/features/chat/Conversation.tsx`, `tests/chat.test.ts`.

- [x] In `tests/chat.test.ts`, change `mount()` to render a small `Stage` component: it calls `useCheckout()`, renders `Conversation` with `control` and `checkout={report}`, and renders `Checkout` (Task 3) when `state.review` is set. Every existing test that presses "Confirm order", "Decline", "Schedule" or "Refresh review" then runs through the real wiring. Tests that used `chat.control.current()` use `chat.control.current.open()`.
- [x] New test: after a `review_required` event, the chat scroll holds no region named "Order review"; the `Stage` holds exactly one.
- [x] New test: `control.approve()` sends the action `approve` with the review's `display_ref`; with no valid review it sends nothing (the guard in `send` stays).
- [x] Code: `useImperativeHandle(control, () => ({ open, approve, decline, schedule }))`, each a `send` of the matching action (`schedule` sends `refresh_review` with `order_at`, as the card does now).
- [x] Code: one effect reports `{ review: visible, updating, expired: !!review && !visible && !moved, busy: blocked }` through `checkout`. It runs when those four values change.
- [x] Code: remove the `ReviewCard` block and the "This review has expired." block from the scroll. Keep the replacement offer, the errors, "Try again" and the receipt where they are.

### Task 3: The checkout section

**Files:** create `src/features/checkout/Checkout.tsx`; rename `ReviewCard.tsx` to `Receipt.tsx` and delete `ReviewCard` from it; `tests/schedule.test.ts`, `tests/receipt.test.ts`.

**What it draws**, in this order, inside `<section aria-label="Order review">`:
1. A row: heading "Review order" (or "Confirm ₹X again" for `high_value`), and the "Schedule" / "Change time" button when scheduling is on and the step is not `high_value`.
2. "Expires h:mm" and "Simulated order · No payment required".
3. "Will be ordered …" when `order_at` is set.
4. Subtotal, Fees, Total.
5. "Deliver to …" with the address, the estimate and the arrival window.
6. The ₹2,000 notice for `high_value`.
7. "Confirm order · ₹X" (or "Schedule order", "Confirm again"), then "Decline".

It does not list the dishes or the requirements: the cart panel shows both directly above. "Edit cart" is gone: the cart is editable in place.

- [x] Move the tests of `schedule.test.ts` from `ReviewCard` to `Checkout` (same assertions on the button, the dialog and the action sent).
- [x] New test: `Checkout` shows the address, the window, the total and the simulated label, and no dish line.
- [x] Code: `Checkout({ review, actions, disabled, scheduling })`, using `SchedulePicker` as now.

### Task 4: The cart panel becomes the checkout

**Files:** `src/features/cart/CartPanel.tsx`, `src/features/Workspace.tsx`, `tests/review.test.ts`.

- [x] Test (through `Page`, as the other tests of `review.test.ts`): pressing "Review order" in the cart puts the region "Order review" inside the complementary landmark "Your cart", and the quantity buttons are still there and enabled once the turn ends.
- [x] Test: with `updating` true the footer shows "Updating your review…" and no "Confirm order".
- [x] Test: with `expired` true the footer shows "The last review expired." and the button "Review order".
- [x] Code (`CartPanel`): new props `checkout: CheckoutState`, `actions: CheckoutControl`, `scheduling`. The footer shows `Checkout` when `checkout.review` is set, the updating line when `checkout.updating`, and otherwise the present footer, with the expiry note when `checkout.expired`. The button "Review order" calls `actions.open()` and no longer closes the phone sheet.
- [x] Code (`Workspace`): `const { state, report, control, actions } = useCheckout()`; pass `control` and `checkout={report}` to `Conversation`, `checkout={state}` and `actions` to `CartPanel`. "Schedule this cart" in the schedules dialog calls `actions.open()`. With no serviceable address "Review order" still opens the preferences, as now.
- [x] Code (`Workspace`): the phone bar's `summary` is "Review order · ₹X" while `state.review` is set.

### Task 5: A re-read after a cart change is quiet

**Files:** `src/features/chat/Conversation.tsx`, `tests/chat.test.ts`.

- [x] Test (extend "reads the review again by itself when the person changes the cart"): after the re-read the chat holds no new bubble and no second "Your order is" line; while it runs the reported state has `updating: true` and no "Genie is working" line shows.
- [x] Test: a quiet re-read that fails shows its error in the chat and reports `updating: false`.
- [x] Code: `send` takes `quiet`. A quiet turn is not added to `history` and its text is not drawn; everything else (phase, lock, recovery, `setReview` on `review_required`) is the same path. `updating` is a state set when the follow effect sends and cleared in `finish()`.

### Task 6: Genie names the cart in its review sentence

**Files:** `backend/app/genie/replies.py`, `backend/tests/genie/test_replies.py`, the tests in `backend/tests/genie/test_chat.py` that quote the sentence.

- [x] Test: the English review line ends with `Say "confirm" or press Confirm order in your cart.`; the scheduled one with `press Schedule order in your cart.`; the Hinglish lines name the same buttons.
- [x] Code: change the four sentence endings in `replies.py`. No other text changes.
- [x] Run the wire sample command from the check list if `tests/genie/test_stream.py` quotes the sentence.

### Task 7: Check the whole flow and record

- [x] Backend and frontend checks, all of them, and `npm run build`.
- [x] The 40-case eval was run after all: the owner asked for the prompt's pointer to the order time to be corrected (`genie-15`). See `PROGRESS.md`.
- [x] In Chromium on the local app with the test account, at desktop and phone width: review from the cart; quantity up and down with the review open; schedule a time; decline; review asked through Genie ("order it"); approve by the button (one simulated order is placed, with the owner's leave); the chat shows the "Order placed" card and never a review card; no console errors.
- [x] `PROGRESS.md`: what was done, what is open.

## Risks and how the plan meets them

- **Approval is the most sensitive flow.** No approval logic moves: `send`, the guards and `turn()` stay in `Conversation`. Only where the buttons are drawn changes. The existing approval tests keep running through the real wiring (Task 2).
- **Two sources of truth.** The cart panel never holds a review of its own; it draws what `Conversation` reports. `report` drops repeats, so there is no render loop.
- **Phone.** The sheet stays open on "Review order", and the bar button names the review when Genie opened it. No automatic opening of a dialog.
- **Chat filling with repeated lines.** The re-read is quiet (Task 5).

## Not in this plan

Moving the replacement offer ("Clear cart") out of the chat: it is Genie's question about a request made in the chat, so it stays. The "Refresh review" button after a failed approval stays beside its error for the same reason. MCP clients are untouched.
