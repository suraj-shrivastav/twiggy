# Twiggy Genie frontend performance

Deferred on 23 December 2026. The owner reported slow interactions during local development. Source review identified the following potential delays. Live API timings are still unknown.

## Measure first

- [ ] Compare cold and warm loads in Next.js development and the static production build with the same backend and account. Record time until search is usable, cart update time and tab return time.
- [ ] Use the browser Network waterfall and trace IDs to separate frontend wait time, API latency and database time. Check how much time the backend spends loading and repricing the cart. Keep credentials and personal data out of traces.

## Changes to evaluate

- [ ] **Startup** — The signed-in path waits for session, then profile, then cart. A populated cart triggers a menu lookup for the restaurant name. After session validation, overlap independent reads where safe and keep the name lookup off the critical path. See `page.tsx` and `Workspace.tsx`.
- [ ] **Cart edits** — `useCart.ts` writes and then fetches the cart again while controls are disabled. Verify which mutations return a complete, current cart before reusing responses. Preserve refresh on conflicts, uncertain writes and replayed responses.
- [ ] **Returning to the tab** — Check for duplicate session, profile and cart reads across visibility, page restore and reconnect events. Coalesce overlapping requests within the same session while preserving account-change checks.
- [ ] **Menu browsing** — `api.ts` uses `no-store`. Evaluate short-lived, session-scoped menu reuse keyed by restaurant, city and filters. Revalidate availability, prices and constraints before ordering.
- [ ] **Feedback** — Give immediate feedback on the affected control and use loading placeholders where waits are visible. Only show confirmed cart totals as final.

Repeat the same measurements after each change. Verify account switching, cart conflicts, reconnects and mobile interactions.
