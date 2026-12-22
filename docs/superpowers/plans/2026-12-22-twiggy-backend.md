# Agent 2 — Backend and core services implementation plan

> For future agent work, use the executing-plans skill. Every checkbox is pending. Use the [master plan](2026-12-22-twiggy-master.md) for shared contracts C1–C3, gates G0–G5 and coordination.

**Goal** — Deliver isolated commerce and order processing, run the shared environment and integrate one deployable release.

**Architecture** — One FastAPI composition root owns identity, HTTP, shared typed commerce services and durable state. Agent 2 mounts Agent 3’s routers and MCP transport here. All monetary and authorization decisions run in commerce.

**Tech stack** — Python 3.11+, FastAPI, Pydantic, async SQLAlchemy/asyncpg, Alembic, built-in Supabase Auth, Supabase PostgreSQL with RLS and pgvector, Docker, Fly.io, pytest, Ruff and a Python type checker.

**Spec** — [PRD](../../../prd.md) · [DevSTD](../../../DevSTD.md) · [Architecture](../../../ARCHITECTURE.md) · [Flows](../../../FLOW_DIAGRAMS.md)

## Global constraints

**You are the only active agent during G0 and G1 once implementation is authorized.** Run B1–B6 and [foundation verification](#foundation-verification) without requesting work, artifacts or acceptance from A1 or A3. Own the [G1 handoff decision](2026-12-22-twiggy-master.md#foundation-handoff). Keep both agents on hold until all required evidence is recorded. Start B7 alongside F1 and I1 after G1 PASS.

Paths are relative to `backend/` unless marked root. Own `app/{api,core,commerce,db}/`, `app/main.py`, shared test setup and matching test subtrees, migrations and Python dependencies. Own root release and configuration files plus the master gate ledger. A3 supplies chat, MCP and connector modules. A1 provides the static web export. Only A2 runs shared migrations, imports, deployment, dependency resolution and integrated builds. Follow DevSTD §§7–10 and obtain explicit authorization for Git actions and publication.

Start each task with a failing test for the named risk. Run the focused suite against a disposable PostgreSQL schema, verify the normal API path, review changed files and publish a handoff. Record evidence and unresolved checks against G0–G5. Use injected time in deterministic tests. Never alter the supplied files to make a case pass.

## B1 · First deployment and integration boundaries · G0

**Start first when authorized.** Own root `Dockerfile`, `.dockerignore`, `.gitignore`, `fly.toml`, `.env.example`, `backend/pyproject.toml`, Python lockfile, `app/main.py`, `app/core/{settings,contracts,telemetry}.py`, `app/api/health.py` and `tests/api/test_smoke.py`.

- [ ] Confirm release authorization and availability of Fly.io, Supabase, and the public repository after unlock. Keep archive, secrets, local logs and sensitive fixtures out of publication. Use PRD §6 to document future provider key names. Lock the foundation dependencies. Coordinate additional dependencies after G1.
- [ ] Once implementation is authorized and the user supplies Supabase MCP, verify the target development project, privileges, schema history, Auth configuration, extension availability and connection mode. Inspect existing objects before provisioning. Use the scoped connection for development administration and verification only. Keep Alembic as the single migration history, apply each revision once and compare the resulting schema with a clean replay. Report missing access as a G1 blocker. Continue isolated preparation while blocked.
- [ ] Put the minimal FastAPI app in Docker first. Include liveness and a temporary bounded SSE smoke path with timestamped events, trace ID and 20-second keepalives. Check the same image locally and on the authorized Fly deployment. Disable auto-stop, set proxy idle timeout to 600 seconds, and observe an uninterrupted deployed connection for over five minutes yourself. Record elapsed time, event timestamps and the corresponding trace in server logs.
- [ ] Publish C1 types and examples before full services. Define verified principal, safe clock and trace context, service inputs/results, domain error codes and redacted details. Add `tests/commerce/fixtures/` for representative outcomes, including challenge and recovery. Validate fixtures against the shared schemas locally. Include the PRD §4 models for all eight tools.
- [ ] Document the future SDK app, lifespan, router, static export and turn-store interfaces. Own C2 payload models in `app/core/chat_contracts.py` and baseline samples in `tests/core/fixtures/`. Describe C3 events and trace context. Export C1 routes and C2 payload schemas to `backend/contracts/openapi.json` as they land. Keep the backend independently runnable with no imports from the future agent modules.
- [ ] Use startup-validated configuration, safe structured logs and per-request trace context. Provide readiness for DB connectivity and applied migrations when available. Retire the smoke-only path after the real streaming check or restrict it to the verification deployment.
- [ ] Define independent server settings for `LLM`, `EMBEDDING`, `STT` and `TTS` from [the environment template](../../../.env.example). Require no AI keys for G1. Validate API root, key and model for each enabled client, plus voice and output format for TTS. Restrict hosted calls to configured HTTPS endpoints. Keep all keys private, support versioned URL prefixes and never reuse another client's credentials implicitly. Check missing speech configuration leaves text ordering available.
- [ ] For a live embedding refresh or semantic query, validate the provider label, model revision and positive expected length. Default `EMBEDDING_SEND_DIMENSIONS` to false. Pass only this client's settings to A3's [OpenAI-compatible connector](../../../ARCHITECTURE.md#openai-compatible-ai-services). Keep ordinary seeding and commerce independent of provider access.

**Exit** — A2 records the successful Docker and Fly.io checks, SSE trace and planned interfaces at G0. Continue local work if hosting is blocked. Keep G0 and G1 open until the real deployment check succeeds.

## B2 · Persistence, import and coverage · G1

**After the first smoke attempt.** Own `app/db/{models,session,import_catalogue}.py`, `migrations/versions/`, `app/commerce/catalogue.py`, `tests/core/test_import.py` and `tests/conftest.py`.

- [ ] Own `app/db/{access,embeddings}.py`, `tests/core/{test_rls,test_pgvector}.py` and associated migrations. Create the private app schema and enable the `vector` extension in Supabase and the isolated test database. Verify extension version and schema resolution. Restrict schema modification to the migration role.
- [ ] Enable RLS and limit grants in every table-creation migration, including future changes. Follow the [access matrix](../../../ARCHITECTURE.md#database-access-and-identity). Cover existing-row access and proposed ownership, parent-child relationships and role-specific operations. Keep support tables private. Separate identity bootstrap, catalogue import, embedding refresh and job privileges from ordinary requests.
- [ ] Add `dish_embeddings` keyed by dish and model revision with input hash, input format version, dimensions, vector and timestamp. Validate dimension agreement, finite values and nonzero norm. Test a known nearest match, stable ties, conflicting model revisions and a preferred but forbidden dish using synthetic vectors. Use exact cosine distance without an approximate index.
- [ ] Build the deterministic embedding input from approved name, cuisine and known structured dish facts. Exclude source prose, rejected labels, private information and volatile operational fields. Verify import and re-import with no model key, no outbound calls and no embedding rows. Invalidate changed hashes and remove orphaned vectors.

- [ ] Define migrations for identity, profile, delivery destination, catalogue and active cart. Add confirmation, checkout, telemetry and optional tables in their owning task. Provide explicit migrate and import commands. Scope fixture creation to the isolated test environment.
- [ ] Import supplied JSON canonically and normalize CSV equivalently, including semicolon-separated allergen values. Preserve stable IDs and reconcile six cities, 120 restaurants, 3,000 dishes, 25 per restaurant, all dish links, 9 explicit closures and whole-rupee prices. Convert once to integer paise. Reject duplicate IDs and broken links. Report null, invalid, quarantined and rejected fields with source IDs.
- [ ] Apply PRD §6 label normalization and review, including NFKC, one line, 1–64 characters and the allowed character set. Reject controls, URLs and markup. Replace unsafe labels with generic ID labels. Keep narrative fields out of commerce DTOs. Verify seeded injection prose stays absent from every catalogue representation.
- [ ] Preserve nullable veg type, Jain flag, spice, prep and allergen coverage. Keep a known-empty allergen list distinct from unknown or malformed data. Run the import twice and compare normalized records and counts. Simulate a partial import failure and confirm the last usable catalogue survives.
- [ ] Choose and document a fixed synthetic destination per city, such as a representative centre derived from that city's coordinates. At a recorded local clock, report per-city open count, count of restaurants with a dish within 30 minutes, and eligible counts for the timed intent conditions using B4's same ETA logic. Save the audit for the G1 handoff and retain mismatches.

**Exit** — A clean database can be seeded by the documented commands. The first report identifies gaps and the raw source IDs behind them. Finalize timed coverage once B4 is ready.

## B3 · Identity and profiles · G1

**Uses B1 and B2.** Own `app/core/{auth,tokens}.py`, `app/api/{auth,profile,eval}.py`, `app/commerce/policy.py` and `tests/api/test_identity.py`.

- [ ] Implement C1 through built-in Supabase Auth for signup, verification, login, recovery, refresh and logout, secure server-managed session, CSRF on cookie writes, logout and revocation. Support address details and coordinates, supported city, diet, allergens and rupee-to-paise conversion. Reject service areas outside the supported city. Document the demo locality anchor where exact coordinates are unavailable.
- [ ] Link each verified Supabase subject to one actor under a unique constraint. Give evaluator users distinct synthetic actor IDs with no customer credentials. Restrict pre-authentication lookups and synthetic bootstrap to their specific operations. Authenticate each session or bearer before binding its actor. Store no application passwords.
- [ ] Under a non-owner, non-superuser runtime role without `BYPASSRLS`, bind the actor for the current transaction only. Never source it from a form or MCP argument. Rebind after external calls and on each stream read. Deny missing or invalid context. Verify no bypass with direct Data API access, privileged keys or leaked session state.
- [ ] Provide issue/revoke for owner-created external credentials. Expose to A3 a verified-principal resolver and server-only delegated bearer issuer, valid for at most ten minutes and bounded by the web session. Refresh only for a live parent session. Reject missing, revoked, wrong-scope and expired credentials on each MCP request.
- [ ] Implement the exact public token route and success shape in PRD §4. Validate before creating anything. Atomically create a new synthetic user, profile, serviceable address and empty cart on every valid call. Use a 24-hour token, public limits of 30/minute and 120/hour per source IP, 429 plus retry delay and separate configurable private harness limits. Clean up expired synthetic sessions.
- [ ] Test two identical valid requests yield different principals. Check cart isolation in B4, then repeat for orders and confirmations in B5–B6 and streams in B7–B8. Assert foreign IDs behave like unknown IDs. Unknown allergen `xyz` must return 422 and `UNKNOWN_ALLERGEN` with no token or profile mutation.

**Exit** — Exercise real account setup, session expiry and revocation via the HTTP API. Prove both eval bearers resolve to distinct principals using the same credential resolver the MCP adapter will consume.

## B4 · Eligibility, search and cart · G1

**Uses B2–B3.** Own `app/commerce/{policy,catalogue,cart,service}.py`, `app/api/{catalogue,cart}.py`, `tests/commerce/test_policy.py` and `tests/commerce/test_cart.py`.

- [ ] Implement the exact diet matrix and all seven allergen labels and aliases from PRD §3. Normalize in code for profiles, HTTP and tools. Intersect valid diets, union exclusions, tighten ETA, and reject explicit widening. Fail closed on required unknown facts. Test vegetarian versus egg, eggetarian versus meat, verified Jain, unknown relevant coverage and Hinglish synonyms.
- [ ] Search by supported city, cuisine and minimum restaurant rating. Require one dish to satisfy all dish-level filters together. Include up to three qualifying matches, stable tie-breaks and bounded cursor pages. Apply local overnight hours and explicit closure. Return unavailable or restricted menu state. Mark spicy at levels 4–5, and require strictly lower spice for a requested reduction.
- [ ] Publish the private ranking interface and G1 fixture from the [master handoff](2026-12-22-twiggy-master.md#semantic-search-handoff). Prove an empty vector table preserves the ordinary order and a highly similar disallowed dish cannot enter it. Keep `ENABLE_SEMANTIC_SEARCH` off and all public schemas unchanged.
- [ ] Share one ETA formula, rounding up prep plus 60 × 1.25 × Haversine kilometres divided by 20. Use longest line prep for cart ETA. Use verified restaurant prep as a fallback. Missing distance or unresolved prep produces a null ETA and cannot qualify for a strict time limit. Test the exact 30-minute boundary and finish the B2 coverage report.
- [ ] Implement one personal single-restaurant draft per owner. Add increments, update replaces desired quantities atomically under expected version, zero lines preserves constraints, and discard starts a new profile-based draft. Check the web add revision under lock and enforce keyed retry semantics now. Protect replacement with the explicit flag. Keep edits recoverable when a line becomes blocked. Recompute authoritative total with zero demo fees.
- [ ] Hold the profile budget as the default cap. Treat an unqualified “under ₹300” as at most 29,999 paise. Accept a verified signed-in amount or protected approval button for a new draft cap. MCP arguments only tighten. Reject an excess-increasing write. Recheck the full payable cap at checkout.
- [ ] Expose the private verified-turn constraint update to A3. Changes advance revision and invalidate previews even when a later add fails. Keep external constraints and mutation atomic. Exercise competing tabs, same-key retry, stale edit, rejected swap, restaurant conflict and cross-surface cart refresh.
- [ ] Emit C3 search counts and committed add/swap events with stable IDs, implementing the event store with this slice. Capture sanitized response samples for G1 and verify a typed search event is readable.

**Exit** — Use real signed-in HTTP requests to search, inspect the menu, add and edit. Test independent principals against the commerce interface and record the final timed coverage audit, typed event and correlated trace.

## B5 · Preview, approval and transaction · G1

**Depends on B4.** Own `app/commerce/{checkout,idempotency}.py`, confirmation/order migrations and `tests/commerce/test_checkout.py`.

- [ ] Bind a five-minute opaque confirmation to owner, cart version, complete priced lines and total, address, constraints and optional delivery window. Supersede the prior pending preview. Reject empty cart, ineligible lines and stale quotes. Return only a safe destination label in the public preview type.
- [ ] Require a valid ID on every placement. Above 200,000 paise the first approved call records a challenge on the original snapshot and returns the challenge outcome with zero orders. A second approval supplies the original ID and valid challenge. Enforce expiry and reject mismatched challenges. Validate the single output object against PRD §4 for both outcomes.
- [ ] Under consistent transaction locks, recheck snapshot, owner, current hours, profile, safety, ETA and price. Atomically consume confirmation and challenge, insert immutable order, lines and initial event, advance and clear the cart, and save the result. Prevent duplicate creation through a unique initial confirmation reference. Inject rollback and competing attempts. Emit preview and committed order events with stable operation IDs as these paths land. Verify rollback leaves no successful order event.
- [ ] Scope retry keys to actor and operation with payload comparison. Identical retries return the stored result. Reject a changed payload with `IDEMPOTENCY_CONFLICT`. For owner-only unkeyed consumed retries return `CONFIRMATION_CONSUMED` and existing ID even after approval expiry while recoverable. Reconcile via history if the ID is lost.
- [ ] Supply controlled tests at ₹2,000 and ₹2,000.01, including initial ₹500 rejection, approved increase, duplicate first-step requests, simultaneous placement, expiry at five minutes and changed prices, location, diet or hours. Keep test-only paise fixtures outside the real catalogue.

**Exit** — Exercise the transaction directly through the typed commerce interface with a verified principal. Assert zero orders for invalid approvals and exactly one after competing valid attempts. Save paired service and browser-safe samples.

## B6 · Orders and simulator · G1

**Uses B5.** Own `app/commerce/orders.py`, `app/api/orders.py`, `app/core/jobs.py` and `tests/commerce/test_lifecycle.py`.

- [ ] Expose owner-scoped history, tracking with chronological events, cancellation and eligibility. Use a controlled clock and persisted timestamps with configurable offsets from placement. Reconcile on worker runs, reads and cancellation under the same lock.
- [ ] Verify PLACED → ACCEPTED at 2 minutes → PREPARING at 5 → OUT_FOR_DELIVERY at 10 → DELIVERED at 16. Cancel only while placed or accepted for immediate orders. At minute five reject cancellation. Cancelled retries return the same terminal state. Verify no duplicate transitions on restart and no later events after cancellation.
- [ ] Include allowed actions, status examples, history projection and actor-scoped cancellation errors in the G1 handoff. Verify clock advancement in a private test never changes production timing.

**Exit** — Verify history, tracking, cancellation and foreign-user denial through the API. Confirm one ordered history despite restarts and racing cancellation.

## Foundation verification

**A2 only, after B1–B6.** Own `tests/api/test_foundation.py`, `tests/core/test_contracts.py`, the baseline schema export and the master ledger. Complete each check before releasing either consumer.

- [ ] Reproduce the locked image, migration and double import in isolation. Run Ruff, the configured type checker and the full backend pytest suite. Check health and database readiness after a restart. Attach commands, counts, dataset audit and G0 deployment evidence.
- [ ] Audit every app table for RLS and grants using actual runtime roles. Exercise two signed-in users, two evaluator principals and missing identity. Test foreign reads, inserts, updates, deletes, reassigned parents, owner spoofing, anonymous access and direct client writes. Reuse one pooled connection after commit and rollback. Verify necessary owner operations succeed and foreign access fails. Save a sanitized policy report.
- [ ] Verify extension installation on the target and run the isolated cosine and empty-table tests. Attach extension and schema versions, policy evidence, Auth lifecycle checks, ranker signature, sample inputs and synthetic expected order. Missing RLS, pgvector or built-in Auth evidence blocks G1. Real embedding generation is a G2–G3 task.
- [ ] With a real signed-in test subject, save a profile and address via HTTP, find one matching dish, add, edit and reload the cart. Compare the server's total, active constraints and revision with the database. Repeat reads with a second identity and confirm isolation.
- [ ] With the same principal and persisted cart, call the actual preview service in the private integration suite. Inspect the snapshot, simulate deliberate approval and call placement. Read the receipt and timeline through HTTP, verify cleared cart and persisted order, then advance the clock to delivery. Repeat with another order cancelled before preparation. Never expose a test-only approval route.
- [ ] Run the B3–B6 negative matrix, including unknown allergies, nullable facts, diet and budget traps, rejected external writes versus saved trusted constraints, blocked swaps, wrong-owner access, stale approvals, challenge misuse, duplicate writes and late cancellation. Demonstrate no prohibited mutation or duplicate order. Confirm trace continuity, one committed event per logical write and no private fields in logs.
- [ ] Validate every C1 operation against the service models, including error details, the single placement result and the high-value branches. Check C2 samples for fragmented text, tools, recommendations, cart revision, review, second approval, receipt and error. Verify web samples exclude approval credentials. Document C3 event fields, stable IDs and trace propagation. State which routes are live and which schemas describe future adapters.
- [ ] Record the [master handoff](2026-12-22-twiggy-master.md#foundation-handoff) with the tested build and contract revisions, local startup and verification steps, API URL, port and test database conventions, seed and clock instructions, schema and fixture paths, redacted results and unresolved limitations. Include no secrets. If any required check fails or is unverified, record BLOCKED and rerun after repair. Only record G1 PASS when every check succeeds.

**Exit** — Release both agents on the same revision. A1 begins F1 with the working HTTP API and exported schemas. A3 begins I1 with verified services and shared payload types. Neither consumer's first check is a prerequisite for G1.

## B7 · Parallel hardening, turn persistence and integration · G2–G3

**After G1 PASS, work in parallel with F1 and I1. Deliver persistence before live I4–I5.** Own `app/core/{turns,telemetry}.py`, `app/api/events.py`, associated migrations and `tests/core/test_turns.py`.

- [ ] Keep the G1 API running while consumers integrate. Review auth isolation, concurrent writes, slow queries and event deduplication using actual traces. Fix observed issues and rerun affected foundation checks. Coordinate restarts and preserve the baseline schema.
- [ ] With I4, own explicit batch refresh in `app/db/refresh_embeddings.py` and eligible ranking in `app/commerce/ranking.py`. Validate provider permissions, revision, dimension, input version and cost first. Batch only changed rows within a revision, upsert idempotently and report current, stale and failed counts. Keep provider calls outside transactions. Test restart, partial batch and stale hash.
- [ ] Build the stored revision identity from provider, model, revision label and length. Stage a full new batch for a changed identity. Test switching between equal-length distinct models and between different lengths. Verify coverage and the I6 comparison before activation. Retain the previous working revision for rollback. Key rotation alone must not trigger regeneration.
- [ ] Intersect the ordered MCP shortlist with freshly authorized, eligible IDs before exact cosine comparison. Use original order and dish ID for ties. Preserve the entire eligible baseline if coverage is incomplete, the provider fails or the switch is off. Never convert a denied operation to a search fallback. Send safe ranking metadata to C3. Require I6 comparison and F3 fallback evidence before enabling.
- [ ] Resolve A3's additional Python dependencies centrally. Mount the SDK app and lifespan at `/mcp` as I1–I3 land. Mount the chat router when ready. Refresh OpenAPI and validate compatibility before asking A1 to regenerate. Verify both deployed protocol paths with A3 at G2.

- [ ] Persist owner, conversation and turn IDs, draft revision, active display reference, step, expiry and operation keys server-side. Provide A3 a one-use compare-and-set for current active steps and a way to recover pending operations. Test replayed and simultaneous messages, decline, stale revision and refresh mid-placement.
- [ ] Finish C3 impression ownership, evaluation tagging and checkout event deduplication. Verify trace propagation and privacy with A1 and A3. Provide I6 a test-only fixture in the private harness that creates a normal session for the synthetic subject using B3. Expose no test session route or public bypass. Give I6 isolated test access to committed snapshots and status evidence. Keep diagnostic logs free of sensitive payloads.
- [ ] Add A1's static export build stage, mount static assets after API routes and verify app refresh, streaming and MCP protocol on one deployed origin. Confirm provider outage leaves the commerce paths functional.

**Exit** — I5 and F5 recover a lost response in the integrated image. Verify one order, one event and a correlated trace across Genie, MCP and commerce before I6 measures results.

## B8 · Optional commerce capabilities · G4

Follow the master time limits. Own `app/commerce/{groups,scheduling}.py`, `app/api/orders.py`, `app/core/settings.py` and `tests/commerce/test_extras.py`. Add migrations only for selected features.

- [ ] Publish effective flags to the UI. Test Hinglish aliases, safe history reads, city-only weather context and voice identity through existing boundaries with I7.
- [ ] Stream initial and five-minute snapshots plus immediate transitions for active owned orders. Support reconnect, terminal stop and on-demand fallback.
- [ ] For groups, authorize signed-in invite joins and host-only rotation, revocation, removal and checkout. Keep a separate restaurant-fixed cart. Enforce host budget, each diner's profile and group exclusions. Scope edits to the member and remove lines atomically on departure. Test private failures, revoked invites and host preview invalidation. Extend RLS to active membership and host authority. Verify removal immediately blocks access on the next transaction. Recheck worker permissions for scheduled dispatch.
- [ ] For scheduling, persist an approved 30-minute local window. Dispatch at window start minus quoted ETA. Check future timing, current eligibility and hours covering dispatch and prep. Lock due work and transition once. Delivery is due at the later of placement plus 16 minutes and window start. On a material change move to ACTION_REQUIRED and request fresh review of the existing order per C2. Exercise dispatch 30 minutes in advance with no early delivery. Time out at the earlier of 30 minutes after the change or the original window start. Test cancellation before dispatch, restart and disabling new bookings with active schedules.

## B9 · Integration and release review · G5

- [ ] Run Ruff, type checks, focused and full pytest, a clean database migration/import rehearsal and the locked Docker build. Integrate A1's frontend checks and A3's deployed tests. Confirm the candidate URLs, authorized public repo and evaluator instructions from a clean setup. Repeat the full RLS and grants audit after all migrations. Report the pgvector version, retrieval mode, coverage and semantic benchmark or deferral.
- [ ] Update root README, architecture, environment example and run instructions with real commands, deployment assumptions, seed permissions, protocol compatibility, measured results, known limitations, disabled flags and observed failure remediation. Keep future recipient, warning-only, retention and uptime decisions in the post-assignment backlog.
- [ ] Review the walkthrough with all three agents. Record gate outcomes, required release permissions, outstanding verification and actual submission status. Do not mark publication complete without evidence.
