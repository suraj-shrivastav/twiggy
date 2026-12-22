# Agent 1 — Frontend and UX implementation plan

> For future agent work, use the executing-plans skill. Every checkbox is pending. Use the [master plan](2026-12-22-twiggy-master.md) for shared contracts C1–C3, gates G0–G5 and coordination.

**Goal** — Make the complete simulated order journey usable by keyboard and touch, with visible tool activity, live cart state and deliberate approval.

**Architecture** — The static application reads the signed-in user's web API, sends Genie turns and consumes the app event streams. Commerce owns the price and availability of every displayed line.

**Tech stack** — Next.js static export, TypeScript, Tailwind, shadcn/ui, Vitest and Playwright.

**Spec** — [PRD](../../../prd.md) · [DevSTD](../../../DevSTD.md) · [Architecture](../../../ARCHITECTURE.md) · [Flows](../../../FLOW_DIAGRAMS.md)

## Global constraints

**ON HOLD through G0 and G1.** Do not start setup, UX design, fixtures, tests or implementation until A2 records G1 PASS in the [foundation handoff](2026-12-22-twiggy-master.md#foundation-handoff). A2 must verify deployment, pgvector storage, RLS isolation, built-in Supabase Auth, safety, cart, checkout, tracking, cancellation and telemetry, then publish C1–C3 and the test evidence. A1 has no pre-gate deliverables. After release start F1 independently of A3. If the handoff is absent or blocked, wait.

Own `frontend/` and the final flow-document review. Paths below are relative to `frontend/` unless stated otherwise. A2 owns API schemas, session security, hosting, feature flags and Docker. A2 owns shared C2 payload types. A3 owns event serialization and controller approval logic. Request contract changes from those owners. Use port 3000 with an API development proxy to A2's port 8000, and test the static export at the integrated origin. Keep secrets, delegated MCP credentials, challenge values and tool JSON outside the frontend. Reserve production controls for working features.

Read C1–C3 and DevSTD §§6–10 before starting. For each task, first reproduce the named acceptance case in a test, then implement the UI and rerun. Send the task ID, files, screenshots or redacted check results, limitations and next dependency. Record blocked checks in this file. All Git publication actions require explicit authorization.

## F1 · Static application and client contract · G2

**Start only after G1 PASS.** Use A2's verified API and baseline examples. Own `package.json`, `package-lock.json`, `next.config.ts`, `src/app/`, `src/lib/api.ts`, `src/lib/generated/`, `src/components/ui/`, `tests/contracts.test.ts` and the test configurations.

- [ ] Confirm the handoff build and schema revisions, startup steps, API location, synthetic user instructions and clock. Check API readiness and load `backend/contracts/openapi.json` plus A2's examples from `backend/tests/{commerce,core}/fixtures/`. Report a mismatch to A2 with the revision and failed check. Avoid inventing replacement contracts. Confirm the G1 evidence includes RLS isolation and provider-independent retrieval. Use only the first-party API. Never connect the browser to Supabase MCP, private tables or the embedding provider.

- [ ] Establish a static-export-safe shell with a desktop chat column, persistent cart and mobile cart entry with item count and total. Define shared typography, spacing, focus, error and disabled tokens. Use static routes and query parameters for dynamic order and invite IDs.
- [ ] Define scoped npm scripts for lint, typecheck, test, build and end-to-end checks. Keep UI-only test doubles in tests. Generate TypeScript DTOs from A2's G1 OpenAPI export, including the C2 payloads. Regenerate when B7 adds actual chat routes. Verify optional and nullable fields independently.
- [ ] Create one same-origin request adapter for session cookies, CSRF, typed domain errors, cancellation and request correlation. Handle 401 by clearing user-specific caches and offering sign-in. Prevent cross-account UI state reuse.
- [ ] Verify the empty state, narrow viewport and keyboard navigation. Confirm a static build produces `out/` without a Next.js server. Send A2 the build command, output path and asset routing checks for Docker integration.

## F2 · Accounts and preferences · G2

**Use F1 and the verified B3 HTTP endpoints.** Own `src/features/account/{AuthForm,ProfileForm,TokenPanel}.tsx`, `src/features/account/session.ts` and `e2e/account.spec.ts`.

- [ ] Use A2's built-in Supabase Auth routes for registration, verification if configured, login, recovery, refresh, logout and session expiry. Use C1 for profile completion and enabled controls. Show a recoverable error for invalid credentials and unsupported city.
- [ ] Verify that changing accounts clears recommendations, cart, receipts, stale approval controls and open streams. With two browser contexts, test denied reads and writes to another actor's resources. Render a generic unavailable state without exposing account ownership. Send failures to A2 for RLS investigation.
- [ ] Bind the six supported cities, delivery address, the four diet options, normalized allergen choices and default budget. Convert rupee input to exact paise and format server values in INR. Show unknown allergen and invalid amount errors beside the fields.
- [ ] Permit city-only discovery. Require a serviceable destination for review and return the user to the pending cart after profile completion. Refresh active restrictions after a profile change, including a newly blocked line.
- [ ] List credential metadata without exposing stored secrets. Provide explicit issue and revoke actions for the customer's external bearer. Show newly issued values once, exclude them from analytics, and clear on dismissal. Exercise sign-out and a second sign-in in the same browser.

**Exit** — A fresh customer saves a profile, reloads, sees the same settings, and can correct an unavailable destination. A second customer sees only their own data. Supply A2 the browser evidence.

## F3 · Discovery and live cart · G2–G3

**Use F1–F2 and the verified B4 routes. I4 is needed only for the G3 recommendation journey.** Own `src/features/catalogue/{Results,DishCard}.tsx`, `src/features/cart/{CartPanel,CartLine,Constraints}.tsx`, `src/features/cart/state.ts` and `tests/cart.test.ts`.

- [ ] At G2 use the local test harness to call C1 search and menu through the signed-in browser, then bind a selected result to a real cart write and reload. Verify this path before Genie streaming is available. At G3 repeat via actual I4 recommendations and the integrated static export. Keep test inputs outside the shipped UI.

- [ ] Render structured restaurant and dish matches with price, rating, spice, dietary labels, availability and estimated minutes. Show unknown values explicitly. Distinguish a legitimate empty result from a failed search. Avoid presenting unknown safety data as a match.
- [ ] Use the same cards for structured and pgvector-assisted recommendations. Preserve server order, recommendation ID and visible ranks. Keep explanations grounded in returned dish facts. Never infer allergens or ingredients from similarity. Keep embedding inputs, scores, model keys and vector controls out of the browser.
- [ ] With I4 and B7 compare a soft preference, an exact dish request and no eligible dishes. Check latency, loading and keyboard focus. For disabled search, missing vectors, stale data or provider timeout, verify ordinary eligible order and unchanged cart. Verify authorization failures remain errors. Confirm an OpenAI-compatible embedding provider switch requires no browser configuration or rebuild. Capture the result for G3.
- [ ] Bind add, increment, decrement, remove and atomic swap to the cart contract. Send a stable operation key on every write and the current version on adds and edits per C1. Refresh on reload, tab return and reconnect. Keep the displayed total and restrictions from the latest authoritative revision. Ignore older snapshots and refetch on a version conflict.
- [ ] On a restaurant conflict, identify the existing and requested restaurants and ask once before sending the replacement flag. On a rejected add, retain existing lines, show the block and give an eligible alternative if available. A blocked item has no override control.
- [ ] Distinguish removing all lines from signed-in discard. Show the exact proposed amount on the budget approval button and refresh the cart after approval. Invalidate the local approval action when any server revision changes.
- [ ] Record an impression only when the ranked cards are displayed, using the server recommendation ID and rank. Test duplicate render, reload and scroll behavior with B7. Report changes to A3 if suggested IDs lack attribution metadata.

**Exit** — A real search produces a committed cart in the deployed UI. Test two tabs, out-of-order events, empty cart, declined replacement and allergy rejection. Confirm a typed “no peanuts” still appears after a failed Genie add.

## F4 · Conversation and stream recovery · G2–G3

**Start with F1–F3 and A2's G1 C2 samples. Add I1 wire cases when available. Verify live with I4–I5 and B7 at G3.** Own `src/features/chat/{Composer,Transcript,ToolActivity}.tsx`, `src/features/chat/stream.ts`, `tests/stream.test.ts` and `e2e/chat.spec.ts`.

- [ ] Submit a stable client turn ID and bind the returned conversation ID. Implement C2 fetch streaming, including fragmented UTF-8 text, multi-line frames, keepalive comments, sequence deduplication, terminal events and interrupted connections.
- [ ] Render partial replies and human-readable action labels with pending, successful and failed states. Use separate structured result components. Keep focus in the composer and announce completed actions and errors with a live region. Avoid announcing each token.
- [ ] For an ambiguous quantity edit, render the single clarifying question and keep the prior cart. For a clear referent, show the committed quantity. Test a replacement where the new item has a lower confirmed spice level.
- [ ] Mark the cart as syncing on disconnect. Fetch the existing turn and current authoritative state. Reconcile a lost write before allowing resubmission. Disable review actions if visibility or step cannot be confirmed. Exercise dropped text, dropped cart success and a stalled model. On ranking fallback, present ordinary results once without an extra impression or an unsupported claim of personalization.

**Exit** — Compare UI outcomes with A3's real stream and A2's stored cart. Verify a repeated turn produces one cart change. Share the trace ID and last confirmed event sequence for any mismatch.

## F5 · Preview and checkout · G2–G3

**Use F3–F4 and B5's safe review samples at G2. Verify real approvals with I5 at G3.** Own `src/features/checkout/{ReviewCard,ApprovalControls,Receipt}.tsx` and `e2e/checkout.spec.ts`.

- [ ] Display a persistent review card with restaurant, each quantity and line price, charges, full total, constraints, exact authenticated address, ETA, simulated order label, expiry and optional delivery window. Show edit, decline and confirm actions with distinct accessible labels.
- [ ] Send only the active display reference and step with a confirmation action or typed reply. A3 applies the allowlist. Prevent double submit, clear the old step after any response, and keep placement pending until commerce confirms an order.
- [ ] For a second approval, present the exact total again with a distinct prompt and decline path. Confirm that the first response creates zero orders. Render scheduled state using the order lifecycle field.
- [ ] Exercise stale or superseded reviews, another tab changing the cart, expiry, closure between preview and approval, “yes, but make it two,” failed placement, and reconnect after commit. Recover the original receipt and discard stale controls.

**Exit** — Verify exactly one approval at ₹2,000 and two distinct approvals at ₹2,000.01 using B5's controlled fixtures. Confirm a prior preview and repeated button click cannot place a second order.

## F6 · Tracking, accessibility and integrated browser checks · G3

**Uses B6 and I5.** Own `src/features/orders/{OrderTimeline,CancelAction}.tsx`, `e2e/orders.spec.ts` and `e2e/accessibility.spec.ts`.

- [ ] Show order ID, status, verified time and simulated progression. Bind refresh and cancellation to current eligibility. Reconcile a cancellation that races with the transition to preparing. Mark disconnected data as stale.
- [ ] Run signup through tracking on desktop and a 360 px viewport. Check zoom, drawer focus restoration, keyboard-only use, text alongside status colors, error announcements and long dish names. Record any manual screen-reader check separately.
- [ ] Coordinate a second client with A3 using the same account. Change its cart after web preview and verify web reapproval. Verify an unrelated account cannot see or cancel the first order.

**Exit** — A2 receives browser results for recovery, cross-surface edits, cancellation and accessibility. A3 receives a reproducible user-turn sequence for failed evals.

## F7 · Optional surfaces · G4

**Wait for G3.** Use the [time boxes and flags](2026-12-22-twiggy-master.md#optional-work-budget). Put feature-specific components under `src/features/` and exercise enabled and disabled states in `e2e/extras.spec.ts`. Each row needs a live result from its backend or connector.

- [ ] **Hinglish** — Render a mixed-language turn and the correct allergen chips. Verify the standard confirmation step remains visible.
- [ ] **Preference memory** — Explain a repeat suggestion using actual history provided by I7. Exercise a new customer and a newly ineligible favorite.
- [ ] **Live tracking** — Bind B8's authenticated order stream. Check initial, transition and five-minute statuses, reconnect and terminal stop. Retain manual refresh.
- [ ] **Time and weather** — Show brief attribution for a supported city-level suggestion. Verify normal results when weather is unavailable.
- [ ] **Shared orders** — Show create with exclusions, invite, rotate, authenticated join, own-line controls, leave, host removal and revocation. Consume the role-specific C2 group result. Identify host-only checkout. Test guest edits invalidating a host preview, privacy and the host's total budget across two browser contexts.
- [ ] **Voice** — Use only the first-party transcription and playback routes regardless of provider. Start recording on explicit input, show progress and editable transcript, require the customer to submit it through chat, and provide playback stop and text fallback. Test denied mic access, independent STT and TTS failures and a model switch without a frontend rebuild. A failed playback must never repeat a chat turn.
- [ ] **Scheduling** — Show a resolved local date, 30-minute window, scheduled receipt, cancellation and changed-quote review. Keep the worker timeout and next action understandable.

## F8 · Candidate sign-off · G5

- [ ] From the frontend directory run the agreed npm lint, typecheck, test, build and Playwright scripts against the final served image. Check that browser test mode and fixture responses are absent from the release path.
- [ ] Repeat one real signup-to-order, one blocked cart and one network recovery. Confirm enabled controls work with the deployed endpoints. Check sensitive data is absent from captured evidence.
- [ ] Reconcile [flow diagrams](../../../FLOW_DIAGRAMS.md) with observed behavior, including any disabled features. Send A2 the exact scripts, browser versions, measured outcomes, walkthrough sequence and known limits. Leave unresolved failures open.
