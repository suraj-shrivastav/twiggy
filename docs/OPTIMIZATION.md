# Twiggy Genie performance

## Latency diagnosis, 23 December 2026

**Cause:** the app makes many sequential database round trips per request, and each round trip from the live app to the database is slow. The two multiply. Python and frontend rendering time are small in comparison.

### Measurements

Live app, timed from a machine in India:

| Request | Database work | Time |
| --- | --- | --- |
| `/`, `/api/health/live`, anonymous `/api/session` | none | 0.10 to 0.15 s |
| `/api/health/ready` | one transaction, two statements | 1.40 s |

Round trips per request, counted on a local database behind a proxy that adds a fixed delay:

| Request | Transactions | Statements | Round trips | Without `pool_pre_ping` | Live estimate today |
| --- | --- | --- | --- | --- | --- |
| Readiness | 1 | 2 | 7 | 4 | 1.3 s (measured 1.4 s) |
| Session, signed in | 2 | 5 | 16 | 9 | 2.8 s |
| Profile | 2 | 5 | 16 | 9 | 2.8 s |
| Orders | 2 | 4 | 15 | 8 | 2.6 s |
| Menu | 2 | 7 | 18 | 12 | 3.1 s |
| Cart read, search | 2 | 8 | 19 | 13 | 3.3 s |
| Cart add | 2 | 23 | 35 | 29 | 6.1 s |

The signed-in live figures are estimates (round trips times 175 ms). Agent 1 measured similar times in local development, where the Mac is 140 ms from the database: session 2.16 s, cart writes 6.01 s.

### Causes, largest first

1. **Distance between app and database.** Readiness implies about 175 ms per round trip. The database is in `eu-west-1` (Ireland). The deploy notes ask for Frankfurt, which would be roughly 25 ms away. The service is therefore probably in another region, most likely Singapore. This is an inference: confirm it under Render, Settings, Region.
2. **`pool_pre_ping`** (`backend/app/db/session.py`). It tests the connection before every transaction and costs about 3 round trips each time, 6 per request.
3. **Two transactions per signed-in request**, one to verify the session and one for the work. Each also pays for begin, role selection and commit.
4. **Cart add runs 23 statements**, one after another.
5. **The web app waits in series.** Startup loads session, then profile, then cart. After a cart write it reads the cart again, so one click costs about 9 s today.

The free Render plan also sleeps after 15 idle minutes. That affects only the first request; the external monitor prevents it.

### Fixes, in order

- [ ] Run the app next to the database. Render cannot move an existing service: create a new one in Frankfurt, then update `APP_BASE_URL`, `API_BASE_URL`, `SUPABASE_AUTH_REDIRECT_URL`, the Supabase redirect allow list and the monitor. Expected: about 7 times faster, so cart add near 0.9 s and reads near 0.4 s.
- [ ] Replace `pool_pre_ping` with `pool_recycle`. A dropped connection can then fail one request with a retryable error. Expected: about 6 fewer round trips per request.
- [ ] Reuse the cart returned by a successful write in the web app. Keep the reread after conflicts and uncertain writes.
- [ ] Batch the cart add statements, and only then consider merging the session check into the work transaction.

Measure again after each step.

## Earlier frontend notes

Frontend checks recorded earlier on 23 December, before the diagnosis above. Deferred by the owner.

### Measure first

- [ ] Compare cold and warm loads in Next.js development and the static production build with the same backend and account. Record time until search is usable, cart update time and tab return time.
- [ ] Use the browser Network waterfall and trace IDs to separate frontend wait time, API latency and database time. Check how much time the backend spends loading and repricing the cart. Keep credentials and personal data out of traces.

### Changes to evaluate

- [ ] **Startup** — The signed-in path waits for session, then profile, then cart. A populated cart triggers a menu lookup for the restaurant name. After session validation, overlap independent reads where safe and keep the name lookup off the critical path. See `page.tsx` and `Workspace.tsx`.
- [ ] **Cart edits** — `useCart.ts` writes and then fetches the cart again while controls are disabled. Verify which mutations return a complete, current cart before reusing responses. Preserve refresh on conflicts, uncertain writes and replayed responses.
- [ ] **Returning to the tab** — Check for duplicate session, profile and cart reads across visibility, page restore and reconnect events. Coalesce overlapping requests within the same session while preserving account-change checks.
- [ ] **Menu browsing** — `api.ts` uses `no-store`. Evaluate short-lived, session-scoped menu reuse keyed by restaurant, city and filters. Revalidate availability, prices and constraints before ordering.
- [ ] **Feedback** — Give immediate feedback on the affected control and use loading placeholders where waits are visible. Only show confirmed cart totals as final.

Repeat the same measurements after each change. Verify account switching, cart conflicts, reconnects and mobile interactions.
