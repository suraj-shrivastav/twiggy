# Mascot Emotions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Miso, the mascot, reacts to six more things the person does or that happen to their order, without ever acting on its own clock.

**Architecture:** The mascot already has one grammar: the app's state becomes an event (`application/signals.ts`), one rule turns an event into a mood and a line (`domain/rules.ts`), one table draws a mood (`ui/faces.ts`), and `application/mind.ts` holds the timers. Every item below is a new event, a new rule or a new face line in those same places. Nothing is added beside them.

**Tech Stack:** Next.js 16, React, TypeScript, Vitest with Testing Library, plain CSS in `src/app/globals.css`.

**Spec:** the owner's request of 25 December 2026 and the list agreed in chat (the six items under "What is built").

## Global Constraints

- All paths are under `frontend/`. Work on branch `fix/stage-look` in the worktree `twiggy-voicefix`.
- The mascot is decoration. It stays hidden from assistive technology and is never a control.
- Approval, trouble, offline and an open dialog keep Miso still and silent. No item may change that.
- One reaction per event. A thought line has at most four words.
- No timer makes Miso speak. Timers only end a reaction.
- The domain folder imports nothing outside itself and touches no browser object (`tests/mascot-boundaries.test.ts`). The rest of the app reaches the mascot through `features/mascot/index.ts` only.
- Each task: write the test, watch it fail, write the code, run `npm test`, `npm run lint`, `npm run typecheck`.
- Commit only when the owner says so. No AI attribution in any commit.

## What is built

| # | Trigger | Face | Line |
|---|---------|------|------|
| 1 | The person types in the chat field | `watching`: eyes down at the field, head tilted | none |
| 2 | An order moves on, seen by the 30 second order read | accepted: `nod`; preparing: `waiting`; out for delivery: `lookout`; delivered: `feast` | "Chef said yes." / "Smells good already." / "Rider on the way!" / "Dig in!" |
| 3 | A dish leaves the cart | `concerned` face | "Aww." |
| 4 | The person sends a message | `nod`, for 0.7 seconds | none |
| 5 | An order is booked for later | `nod` | "Noted for later." |
| 6 | First visit of the day after 11 pm | `foodComa` | "Midnight snack?" |

## File Structure

- `src/features/mascot/domain/mascot.ts`: moods `watching` and `lookout`; situation `typing`; events `said` (replaces `craving`), `dish_removed`; order stages `accepted`, `onTheWay`, `scheduled`; meal `midnight`; `Moment.ms`.
- `src/features/mascot/domain/rules.ts`: the new rules, `TYPING_MS`, `BRIEF_MS`, `mealAt` for midnight, `typing` in `settle` and `ambient`.
- `src/features/mascot/application/signals.ts`: `said` and `dish_removed` in `eventsBetween`; the full status table in `orderEvent`; `situationIn(scene, { asleep, typing })`.
- `src/features/mascot/application/mind.ts`: `typed()`, `listed(orders)`, a moment's own length.
- `src/features/mascot/index.ts`: `reportTyping()`, `reportOrders(orders)`.
- `src/features/mascot/ui/faces.ts`, `ui/Miso.tsx`: eyes `down`, faces `watching` and `lookout`.
- `src/features/chat/Composer.tsx`: calls `reportTyping()` when the field changes.
- `src/features/orders/signals.ts`: calls `reportOrders(all.orders)` after each read.
- `src/app/globals.css`: head tilt for `watching`.
- Tests: `tests/mascot-domain.test.ts`, `tests/mascot-signals.test.ts`, `tests/mascot-ui.test.ts`, `tests/chat.test.ts` or `tests/greeting.test.ts` for the composer call.

---

### Task 1: A moment can be brief, and a sent message gets a nod (item 4)

**Files:** `domain/mascot.ts`, `domain/rules.ts`, `application/signals.ts`, `application/mind.ts`, both mascot test files.

**Interfaces produced:**
- Event `{ kind: "said"; id: string; craving: boolean }` replaces `{ kind: "craving"; id }`. One message is one event, so two reactions cannot compete.
- `Moment.ms?: number`: how long the reaction stays. `Mind.react` uses `moment.ms ?? MOMENT_MS`.
- `BRIEF_MS = 700` in `rules.ts`.

- [x] Test (domain): `react({ kind: "said", id: "t1", craving: true }, fresh)` gives mood `hungry` with its line; with `craving: false` gives mood `nod`, no line, `ms` equal to `BRIEF_MS`.
- [x] Test (signals): a new turn with text "dinner ideas" gives `[{ kind: "said", id: "t2", craving: false }]`; "I'm hungry" gives `craving: true`. A turn without text (a button) gives nothing.
- [x] Test (mind): after a plain message the mood is `nod`; after `BRIEF_MS` it is back to what the scene asks (`thinking` when busy).
- [x] Rule: `Rule` gets `ms?: number`; `react` copies it into the moment. The craving rule keys on `e.craving`; a second rule `{ on: "said", mood: "nod", ms: BRIEF_MS, key: (e) => "heard:" + e.id }` follows it.
- [x] `eventsBetween`: push `{ kind: "said", id: turn.id, craving: voicesCraving(turn.text) }` for each new turn with text.
- [x] `Mind.react`: `setTimeout(..., moment.ms ?? MOMENT_MS)`.

### Task 2: A dish leaves the cart (item 3)

**Files:** `domain/mascot.ts`, `domain/rules.ts`, `application/signals.ts`, tests.

**Interfaces produced:** event `{ kind: "dish_removed"; id: string }`, where `id` is `cart_id:cart_version`. One event per cart change, however many dishes left.

- [x] Test (signals): same cart, quantity 2 then 1 gives one `dish_removed`; a dish gone gives one; a different `cart_id` gives none (the cart of a placed order is closed and replaced, and that is not a loss). The old test "a lower one as nothing" is rewritten to this.
- [x] Test (domain): the event gives mood `concerned`, line "Aww.".
- [x] `eventsBetween`: when `sameCart` and some dish of `before` has a lower quantity in `after` (or none), push the event. It goes before the order event, so an order placed in the same change still wins.
- [x] Rule: `{ on: "dish_removed", mood: "concerned", line: "Aww.", key: (e) => "gone:" + e.id }`.

### Task 3: The whole order journey, and bookings (items 2 and 5)

**Files:** `domain/mascot.ts`, `domain/rules.ts`, `application/signals.ts`, `application/mind.ts`, `index.ts`, `ui/faces.ts`, `src/features/orders/signals.ts`, tests.

**Interfaces produced:**
- Stage is `"scheduled" | "placed" | "accepted" | "preparing" | "onTheWay" | "delivered" | "cancelled"`. `orderEvent` maps every status that has a stage: `SCHEDULED`, `PLACED`, `ACCEPTED`, `PREPARING`, `OUT_FOR_DELIVERY`, `DELIVERED`, `CANCELLED`.
- Mood `lookout`: `{ eyes: "side", mouth: "smile", arms: "wave" }`.
- `Mind.listed(orders: Order[])`: the first list is the baseline and causes nothing, in line with "the first look reports nothing". Later lists cause one event for each order whose status is new or changed.
- `ordersListed(orders)` in `mind.ts` and `reportOrders(orders)` in `index.ts`, built like `orderSeen` and `reportOrder`.

- [x] Test (signals): `orderEvent` for `ACCEPTED` is stage `accepted`, for `OUT_FOR_DELIVERY` is `onTheWay`, for `SCHEDULED` is `scheduled`. The old line expecting `undefined` for `OUT_FOR_DELIVERY` is replaced.
- [x] Test (domain): the four new or changed lines: accepted `nod` "Chef said yes."; onTheWay `lookout` "Rider on the way!"; scheduled `nod` "Noted for later.".
- [x] Test (mind): `listed([order("PREPARING")])` first: mood stays `idle`. Then `listed([order("OUT_FOR_DELIVERY")])`: mood `lookout` with its line. The same list again: nothing new.
- [x] Test (orders signals, in `tests/receipt.test.ts` beside the existing navbar test or a small new test): after `useOrderSignals` reads, `reportOrders` was called with the orders of `/orders`. Mock `../src/features/mascot`.
- [x] Code: the stage type, the status table, three rules, the face, `Mind.listed`, the two door functions, and one line in `useOrderSignals` after the read: `reportOrders(all.orders)`.

### Task 4: Miso watches the field while the person types (item 1)

**Files:** `domain/mascot.ts`, `domain/rules.ts`, `application/signals.ts`, `application/mind.ts`, `index.ts`, `ui/faces.ts`, `ui/Miso.tsx`, `src/features/chat/Composer.tsx`, `src/app/globals.css`, tests.

**Interfaces produced:**
- Situation `typing`, placed in `settle` after `thinking` and before `asleep`; `ambient.typing = "watching"`.
- `TYPING_MS = 1500` in `rules.ts`.
- `situationIn(scene, now: { asleep: boolean; typing: boolean })`.
- `Mind.typed()`: sets typing, restarts a `TYPING_MS` timer that clears it, and counts as activity (wakes Miso, restarts the nap timer). `typingSeen()` in `mind.ts`, `reportTyping()` in `index.ts`.
- Eyes `down` (pupils low and toward the field); face `watching: { eyes: "down", mouth: "small", arms: "down" }`.

- [x] Test (domain): `settle({ typing: true })` is `typing`; with `thinking: true` too it is `thinking`; `present("typing", undefined).mood` is `watching`.
- [x] Test (mind): `typed()` gives mood `watching`; `TYPING_MS` later it is `idle`; a second `typed()` inside that time keeps it; under approval it stays `attentive` and still.
- [x] Test (ui): the existing "draws every mood" loop covers the new faces. Add: eyes `down` draws pupils lower than eyes `open`.
- [x] Test (composer): typing a letter in "Message Genie" calls `reportTyping` once per change. Mock `../src/features/mascot`.
- [x] Code as listed. In `Composer.tsx` the call sits in the field's `onChange`, next to `setText`. A reaction (a moment) still wins over `watching`, as it does over `thinking`.
- [x] CSS: `.mascot[data-mood="watching"] .miso-head { transform-origin: 50% 68%; transform: rotate(4deg); }`. Check the direction in the browser; the head must lean toward the field.

### Task 5: Midnight snack (item 6)

**Files:** `domain/mascot.ts`, `domain/rules.ts`, tests.

- [x] Test (domain): `mealAt(23)` and `mealAt(1)` are `midnight`; `mealAt(4)` is undefined; the event gives mood `foodComa`, line "Midnight snack?".
- [x] Code: `meal: "lunch" | "dinner" | "midnight"`; `mealAt` returns `midnight` for hours 23, 0, 1 and 2; one rule before the general mealtime rule, with a key only when `e.meal === "midnight"`. The once-a-day memory in `Mind.observe` already covers it.

### Task 6: Check and record

- [x] `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`.
- [x] In Chromium on the local app: type in the field (eyes go down, then back); send a message (nod, then thinking); add and remove a dish ("Aww."); screenshots at desktop and phone width; no console errors.
- [x] Add a section to `PROGRESS.md`: what was done, what is open.

## Not in this plan

Eyes that follow the pointer, hiding the eyes while typing, idle chatter on a timer, sounds, and reactions to budget or allergy blocks. Each was weighed and left out: it distracts, or it makes light of a serious moment.
