# Twiggy Genie master implementation plan

> For future agent work, use the executing-plans skill and the checkboxes in each linked plan. All work is pending. These documents describe future changes only.

**Goal** — Deliver a working web and external MCP ordering journey with deterministic safety, independently verifiable checkout, and reproducible evaluation evidence.

**Architecture** — One FastAPI application serves a static Next.js build, the first-party API, Genie, SSE and authenticated Streamable HTTP at `/mcp`. Both interfaces dispatch to one commerce layer backed by PostgreSQL. A persisted clock-driven simulator and optional jobs run in the same deployment.

**Tech stack** — TypeScript, Next.js static export, Tailwind, shadcn/ui, Python 3.11+, FastAPI, Pydantic, async SQLAlchemy/asyncpg, Alembic, built-in Supabase Auth and Supabase PostgreSQL with RLS and pgvector, official Python MCP SDK v2, independently configurable OpenAI-compatible LLM, embedding, STT and TTS clients, Docker and Fly.io. Use pytest, Vitest and Playwright. Keep weather and voice behind their feature switches.

**Spec** — [PRD v1.4](../../../prd.md) · [Development standards](../../../DevSTD.md) · [Architecture](../../../ARCHITECTURE.md) · [Flows](../../../FLOW_DIAGRAMS.md) · [Seed contract](../../../twiggy_genie_v1/README.md)

## Global constraints

**Start rule — foundation first.** Once implementation is authorized, only Agent 2 (A2) starts. Agent 1 (A1) and Agent 3 (A3) remain idle through G0 and G1, including setup, design, mock work and test preparation. They start independently at F1 and I1 only after A2 records **G1 PASS** with evidence in the [foundation handoff](#foundation-handoff). A deadline, partial build or verbal estimate cannot release either agent.

The assignment brief governs grading. PRD §§3–4 own the public contract. Private routes and file paths below are planning decisions for the empty application workspace. Preserve source IDs and keep supplied files read-only. Consult the relevant PRD section before each task. Escalate genuine contract conflicts to the lead with a concrete failing case.

- Three agents share one checkout and one device. One human owns release decisions. Use the normal branch and existing working tree. Only explicitly authorized Git or external publication actions may proceed. Follow DevSTD §10 for small Conventional Commits, validation, attribution and PR descriptions. Never reset another agent's work.
- Each agent runs the same loop per task. Read the current contract, identify the first failing example, implement the smallest complete change, exercise success and failure paths, review the diff including untracked files, and record the evidence and documentation impact. Check off a task only after its exit check.
- No application, deployed endpoint or completed gate is assumed. The PRD targets 21–24 December with assumed submission Friday 25 December 2026. Start at G0 even if a calendar date has passed. Recheck the remaining time at each gate.

## Three workstreams and exclusive ownership

| Owner and plan | Exclusive write area, relative to the repository | Primary handoff |
| --- | --- | --- |
| [Agent 1 — Frontend and UX](2026-12-22-twiggy-frontend.md) | `frontend/` including its manifest, lockfile, generated client, component tests and browser journeys. Owns `FLOW_DIAGRAMS.md` at final review. | Static export at `frontend/out/`, user-visible state and consent evidence, browser regression results. |
| [Agent 2 — Backend and core](2026-12-22-twiggy-backend.md) | `backend/app/{core,commerce,db,api}/`, `backend/app/main.py`, package initializers outside delegated subtrees, `backend/tests/{core,commerce,api}/`, shared test setup, migrations, Python manifest and lock, root Docker/Fly, CI, ignores, `.env.example`, README, architecture and master tracker. | Composition root, identity, shared types, services, deployment and database. Sole release integrator. |
| [Agent 3 — AI, MCP and connectors](2026-12-22-twiggy-ai-mcp.md) | `backend/app/{genie,mcp_server,connectors}/`, their tests in matching `backend/tests/` subtrees, `evals/` and sanitized reports. | MCP registry and client, chat events, provider adapters, end-to-end evaluation and protocol evidence. |

Each agent edits only its own task checkboxes. A2 edits this plan's gate ledger. A1 and A3 send release notes and required environment keys to A2 for consolidation. Leave the source specifications and seed archive alone during feature work. A2 owns shared C1–C3 schemas, baseline fixtures, generated OpenAPI export and application wiring. From G2, A3 owns MCP bindings, stream serialization and additional protocol and chat fixtures. A1 consumes both and owns generated TypeScript only. Regenerate from the producer's current schema. Avoid hand-maintained parallel model definitions and parallel changes to package locks.

**Workload balance.** A2 owns the solo phase, including the deployed SSE smoke test and all foundation acceptance tests. After G1 the work splits. A1 owns all browser tests including cross-surface approval and reconnect, UX evidence, and static export checks. A3 prepares the grader harness and runs Inspector, integrated chat streaming checks and model trials while A2 owns deployment. A1 can check deployed flows and A3 can score cases while A2 diagnoses transaction failures. Move verification work first if an agent stalls. Transfer a module only through an explicit handoff naming the new sole editor.

## Coordination on one machine

1. On activation at the assigned gate and before changing a shared boundary, announce task ID, intended files, dependencies and local resources. Read current status and respect all existing edits. Use each agent's task list as its queue. A task can be **pending**, **active**, **blocked**, **ready for review** or **verified**.
2. A2 runs the shared API on port 8000, owns the local Python environment and is the only migration, seed or deployment operator. A1 owns port 3000 and the browser output directory. A3 uses the running API for real calls and isolated in-process fixtures or ephemeral ports for test doubles. Reserve the affected resource before restarting or switching builds. Agree a free replacement if occupied. A2 alone uses the owner-provided Supabase MCP connection after authorization. Check the project and scope before provisioning. Keep development administration separate from the public Twiggy MCP endpoint. Record all schema and policy changes in Alembic.
3. Use an isolated test database or schema per test worker with distinct synthetic users. A2 publishes the test connection convention and fixture clock. A3 runs live provider evals serially with a distinct run ID. Serialize full Docker builds, browser suites, full DB migrations and measured runs on this device. Keep smaller unit and contract suites parallel. Use private runtime configuration for keys.
4. Producer sends **task ID / contract revision / affected paths / example or fixture / check and result / remaining risks / next consumer**. A consumer acknowledges by exercising the interface and returns the failing input and trace ID if blocked. A2 records the gate result. Do not paste credentials, addresses, raw user text or model payloads in handoffs.
5. For a contract change, notify both consumers first. Add an example and failing compatibility check, change the canonical schema, regenerate, exercise both adapters and rerun affected journeys. Keep new required-tool arguments optional. Freeze after the two deployed protocol checks. Reopen only for an identified defect with rerun evidence. Avoid edits to a feature's producer and its generated output by the same two agents at once.

## Shared integration contract

### C1 · Commerce and identity

A2 publishes `backend/app/core/contracts.py` for shared value types and `backend/app/commerce/service.py` for the typed application interface. Use the [eight schemas and shared types in PRD §4](../../../prd.md#required-tool-schemas) verbatim for inputs, output fields, nullability and error details. A3 owns transport binding. A1 consumes web-safe OpenAPI types. For each operation the service receives verified principal, validated input, trace context and optional write key. It returns the corresponding result or typed domain failure. The principal comes from auth. A client-supplied owner is invalid.

**Identity and database.** FastAPI mediates built-in Supabase Auth and maps verified subjects and synthetic evaluator identities to internal actors. A2 binds each verified actor transaction-locally under a non-owner role subject to RLS. Require grants and policies on every application table from its first migration. Apply the [access matrix](../../../ARCHITECTURE.md#database-access-and-identity) to direct SQL, pooled connections, background jobs and optional features. A1 and A3 receive only application interfaces, never administrative credentials.

| Surface | Agreed input and response |
| --- | --- |
| Public evaluator | `POST /api/eval/token` accepts diet, allergen strings, supported city and rupee budget. Success returns exactly the token field for a fresh synthetic identity. A2 tests the exact example in the PRD. |
| Web identity | `POST /api/auth/signup` and `/api/auth/login` accept email and password. Use Supabase Auth for verification and recovery via `GET /api/auth/callback`, `POST /api/auth/recover` and `POST /api/auth/reset` with a verified recovery session. Refresh the session server-side. `POST /api/auth/logout` revokes session. `GET /api/session` returns signed-in state, profile completion, CSRF material and enabled features. `GET` and `PUT /api/profile` use city, address, diet, normalized allergens and default budget in paise. Permit city-only browsing. A2 documents address coordinates and serviceability. A signed-in owner can list, issue or revoke external credentials via `GET /api/mcp-tokens` (metadata only), `POST /api/mcp-tokens` and `DELETE /api/mcp-tokens/{id}`. Mask after one-time display. |
| Commerce HTTP | `GET /api/restaurants`, `GET /api/restaurants/{id}/menu`, `GET /api/cart`, `GET /api/orders`, `GET /api/orders/{id}` expose the matching read models. Use optional cart ID for group selection. `POST /api/cart/items`, `PUT /api/cart`, `POST /api/orders/{id}/cancel` map to the same services as the equivalent tool. Browser checkout runs through C2. Keep web-only budget approval and discard at the two PRD §4 routes. |
| MCP | A2 supplies a verified-principal dependency, 10-minute delegated token issuer bounded by the session and commerce methods matching tool names. A3 exports the MCP ASGI app, its lifespan and chat router for A2 to mount before the static fallback. Set one canonical endpoint at `/mcp`. Genie calls it with the user's scoped server bearer. Avoid self-call deadlocks by releasing database transactions before network calls. |
| Version and error conventions | String IDs, UTC ISO timestamps, `Asia/Kolkata` for local windows, integral paise, positive quantity and monotonic cart versions. Result errors carry code, safe message and typed details. HTTP 401 for invalid credentials, 404 for missing or foreign resources, 409 for conflicts, 422 for malformed fields and unknown allergens, 429 with retry delay for limits. MCP keeps its protocol envelope. |

**Boundary samples to exchange first** — An empty cart, a ₹299.99 cart with constraints, an unknown field value, allergy block, stale version, first preview, high-value challenge, successful order and cancellation rejection. Keep a paired sample for MCP output and its web-safe projection. A2 owns service samples in `backend/tests/commerce/fixtures/`. A2 supplies baseline client-event samples in `backend/tests/core/fixtures/`. After G1, A3 adds transport-specific cases in `backend/tests/genie/fixtures/`. Consume samples as test inputs only.

**Compatibility checks.** On web writes send an idempotency key per logical operation. Use the PRD version field on `update_cart` and the two protected draft actions. For direct web adds use the current revision as an HTTP precondition. Preserve the required MCP add schema for callers without it. An outdated web edit yields `CART_CONFLICT` and a refetch. Check each PRD §4 error with its actual code-specific details and test that errors carry no extra private data. In particular, cover `EMPTY_CART`, `DISH_UNAVAILABLE`, `IDEMPOTENCY_CONFLICT`, `INVALID_HIGH_VALUE_CHALLENGE` and `CANCELLATION_NOT_ALLOWED` in both service and adapter suites.

### C2 · One chat turn and approval

A2 defines shared turn and event payloads in `backend/app/core/chat_contracts.py` and includes their schemas in `backend/contracts/openapi.json` alongside implemented C1 routes. Clearly mark C2 as contract-only at G1. Expose no unfinished chat routes. A1 can generate types and exercise the samples immediately after release. A3 uses these types in `backend/app/genie/events.py` for stream encoding. A2 refreshes the export as routes land and checks compatibility with the G1 baseline.

- Use a same-origin, CSRF-protected `POST /api/chat/turns` with a client turn ID, optional conversation ID on the first turn, and exactly one of user text or a structured action. Actions include review, approve, decline, restaurant replacement, and enabled group commands. Approval requires a server-issued **display reference** and step bound to the owner, conversation, cart revision and current preview. Include the visible reference on typed approval turns as well. The server stores the actual confirmation and challenge.
- Read the streaming response using fetch and SSE framing. Each logical event carries `turn_id`, `conversation_id`, monotonic `seq`, `type`, and a typed payload. Ignore duplicate sequence numbers within a turn. `text_delta` carries display text, `tool_started` and `tool_finished` carry call ID, label and outcome, `recommendations` carries ranked eligible cards and recommendation ID, `cart_updated` carries Cart, `review_required` carries reference, step, cart, address for the authenticated UI, expiry and optional window. `order_updated` carries Order, `error` a safe error, and `done` ends the turn. Keepalive comments carry no application state.
- After a lost connection, read `GET /api/chat/turns/{turn_id}` for the owner's pending, completed or failed turn and current safe result. Refresh cart and order state before enabling edits. Reconcile a pending write using the same turn and operation keys. A repeated turn cannot trigger a second operation. Require a fresh review if the visible state cannot be established.
- A2 owns durable session, turn and approval persistence and atomic compare-and-set on the current step. A3 owns the decision to request a transition and the UI projection. A1 owns what is visible and disabling stale actions. Decline or edit retires the pending approval. A fresh user action after the second prompt is mandatory above ₹2,000.
- A2 owns `GET /api/orders/{id}/events` when live tracking is enabled. Send owner-scoped snapshots with status, event time and monotonically ordered event IDs. This stream runs independently of chat turns. Restore the current status on reconnect.
- For optional flows, use structured actions with the PRD group arguments. A3 sends a private `group_updated` result with the member-safe view, role, allowed actions and a new invite only to the host when issued. A1 keeps invite codes out of chat text. For changed scheduled orders, agree an optional existing-order reference on preview before enabling scheduling. Bind the subsequent approval to that order and its revision, revalidate the revised window and update the same record once. Reject stale, cancelled and timed-out attempts. If this extension cannot pass both protocol suites, keep new bookings off.

### C3 · Data, telemetry and flags

A2 owns the shared clock, settings, DB access, event validation and log redaction. A3 emits model and tool spans under the same trace as each request. A1 sends a visible impression once to `POST /api/events/impressions` using a server-issued recommendation ID and visible dish IDs and ranks. A2 validates ownership and deduplicates, storing ranking version, surface, environment, time and opaque actor. Committed commerce events use the operation ID so retries count once. Exclude eval traffic from preference learning. Keep model inputs, raw chat, precise addresses, secrets, allergy profiles, audio and approval credentials out of diagnostics and product events. Capture safe stage, result, duration, model/prompt version and available usage. No external analytics stack is needed in the assignment.

Use the PRD §8 feature flags, off until verified. A2 publishes supported features through session data and enforces availability server-side. A3 registers only usable optional tools and A1 hides unavailable controls. Keep baseline checkout and access to existing orders functional when an extra is switched off.

### AI provider handoff

A2 owns the server settings in [the template](../../../.env.example). No live AI key is required for G1. A3 verifies [the four API contracts](../../../ARCHITECTURE.md#openai-compatible-ai-services) independently. Check streamed tool calling at G3, batch and single-input embeddings before enabling semantic ranking, and transcription and speech playback at G4. A1 uses only existing first-party routes. Switch one compatible client at a time and verify the others, UI, MCP and approval rules are unchanged. Record the provider, model, capabilities and cost basis per run. Share the existing US$10 budget across services.

### Semantic search handoff

[PRD §3](../../../prd.md#semantic-dish-discovery) governs this recommendation enhancement. `ENABLE_SEMANTIC_SEARCH` is a server-only switch, default off. It is separate from the seven G4 time boxes. Keep all public tool contracts and web card shapes stable.

| Owner and timing | Deliverable and consumer |
| --- | --- |
| A2 · B2–B4, G1 | Enable pgvector in the commerce database. Own private `dish_embeddings`, policy tests, validated input format, baseline candidate order and an exact cosine test. Publish a synthetic fixture and ranker interface without depending on A3. |
| A2 · B7 and A3 · I4, G2–G3 | A3 owns the OpenAI-compatible `POST /embeddings` adapter for validated dish facts and sanitized food preferences. A2 runs the versioned batch refresh and owns scoped database access. Pin provider, model, revision, dimensions, input format and approved usage budget before a live batch. Rebuild and benchmark changed vector spaces before switching traffic. |
| A1 · F3–F4, G2–G3 | Render returned order and verified explanations in existing components. Test switch-off, unavailable provider, stale data and account switching. No browser-side vector logic. |
| A3 · I6 with A2 and A1, G3 | Compare a fixed labeled query set with the switch off and on. Record relevance, hard failures, coverage, cost and latency. A2 enables only after the PRD §7 criteria pass. Keep the structured path and record deferral if evidence or funds are missing. |

**Private interface.** The controller supplies the authenticated context, ordered shortlist from MCP, active criteria and transient query vector with model metadata. Commerce recomputes eligibility, intersects those IDs, and returns only the currently valid IDs in order plus internal mode and fallback reason. Treat identity and policy failures as errors. Missing coverage or a provider failure retains the eligible baseline. C3 records safe mode, model revision, timing, coverage, cost and fallback reason. Exclude raw inputs and vectors.

## Foundation handoff

**Current status — G1 PENDING.** A1 and A3 wait for PASS. A2 owns this decision and the ledger below. Complete B1–B6 and the [backend verification checklist](2026-12-22-twiggy-backend.md#foundation-verification) on a reproducible build. G0 provides deployment evidence. G1 requires every row below to pass.

| Required completion | Evidence A2 must attach before releasing A1 and A3 |
| --- | --- |
| G0 and B1 · Deployment | Locked Docker build, Fly.io HTTPS health check, continuous SSE events for over five minutes on one connection, matching redacted server trace. Recheck readiness against the migrated G1 database. |
| B2 · Data | Migrate from empty, import twice, reconcile six cities, 120 restaurants and 3,000 dishes. Report missing fields, rejected labels, quarantines and per-city 30-minute coverage at a fixed clock. Explain any gaps. |
| B2–B4 · Supabase foundation | Record the verified project, migration revision, extension version and policy audit. Prove exact pgvector ranking with synthetic vectors and normal search with no live embeddings. Test RLS with restricted roles for two customers, two synthetic actors and absent context, including connection reuse after commit and rollback. |
| B3 · Identity | Exercise built-in Supabase Auth signup, login, profile edit, logout, scoped credential issue and revocation. Show two independent users from the exact eval token endpoint. Deny foreign resources, invalid tokens and unknown allergens. |
| B4 · Eligibility and cart | Prove same-dish filtering, ETA, hours, all diet and allergen rules, missing facts, price boundaries, safe swaps, failed writes, replacement, discard and version conflicts. Demonstrate server-authorized budget changes and denied MCP-style widening through service tests. |
| B5 · Checkout | Prove preview binding, expiry, stale and wrong-owner refusal, price and closure rechecks, both ₹2,000 boundaries, idempotency, rollback and a competing placement race. One approved snapshot creates exactly one order. |
| B6 · Lifecycle | Show the entire simulated journey through delivery on a controlled clock. Use separate orders for allowed and late cancellation. Restart and repeat reads with no duplicated transitions. |
| C1–C3 · Interfaces and operations | Validate all eight tool input/result models and errors against PRD §4 at the service boundary. Publish the OpenAPI export, typed chat events, safe examples, service signatures, trace and event conventions. Verify retry deduplication and redaction. Pass backend lint, typing, tests and image build. |

**Record the decision here.** A2 replaces PENDING with PASS only after all rows pass, confirms G0 and marks G1 below, and supplies a dated handoff containing the build identifier, schema revision, RLS evidence, vector fixture and embedding contract, test results and evidence paths, API URL, environment key names, setup and verification commands, synthetic fixture instructions, clock, ports and known nonblocking gaps. Notify both agents of the same revision. No consumer approval is needed to finish G1.

On failure or missing evidence, mark G1 BLOCKED with the failed check, owner and rerun steps. A2 continues independent repairs. Both consumers wait. If the baseline later regresses, reopen G1, pause dependent work, rerun affected checks and share the corrected revision. G1 establishes the commerce baseline. Public MCP compatibility freezes separately at G2. Live chat, LLM and optional provider calls, browser proof, optional features and advanced performance work are outside the foundation.

## Integration sequence and progress ledger

All boxes start open. A2 records date, status, build revision, evidence location, next dependency and blocker owner beside each gate as work proceeds. After G1, fixtures allow parallel work while the live adapters are being connected. A gate requires the real links specified below.

| Gate | Parallel work and dependency | Acceptance evidence and reviewer |
| --- | --- | --- |
| G0 · Solo deployment | A2 alone runs B1, establishes boundaries and verifies the first deployment. | A2 records the deployed stream duration, trace and environment. Both other agents remain on hold. |
| G1 · Commerce foundation | A2 alone completes B2 → B3 → B4 → B5 → B6 and foundation verification. | A2 records the passing handoff above. Release A1 and A3 together only after all checks pass. |
| G2 · Parallel development | A1 starts F1–F3 against C1, then F4–F5 against C2 examples. A3 starts I1–I3 and prepares I6. A2 starts B7, mounts adapters as available and hardens the backend. A2 and A3 agree on the embedding adapter and test corpus. | A1 verifies browser signup, search and cart. A3 proves both deployed MCP modes through checkout. A2 verifies the unchanged commerce baseline and freezes the public contract. |
| G3 · Real Genie | B7 and I4–I5 meet F3–F6. I6 runs against the integrated app. Record the separate ranking comparison or leave semantic search off. | A1 demonstrates real mobile and desktop journeys, lost-response recovery and trace correlation. A3 reports at least 25 supplied cases, all violations and cost. Block extras until all hard failures are resolved. |
| G4 · Optional slices | Each selected feature requires G3 and its three role checks below. Work side by side within a single feature's time box. | A1 records live proof, A2 verifies server control and fallback, A3 verifies tool/provider behavior. Record each disabled feature and reason. |
| G5 · Final candidate | F8, B9 and I8 after baseline stabilization and any enabled extras. | A2 verifies final public URLs and setup. A1 repeats the browser journey on the candidate. A3 reruns both MCP modes, supplied evals and safety cases. The human owner checks publication and submission status. |

- [ ] G0 · A2 verified the Docker deployment, SSE duration and trace
- [ ] G1 · A2 recorded PASS with the complete commerce handoff and released A1 and A3
- [ ] G2 · Both MCP modes and checkout safety verified
- [ ] G3 · Real chat, recovery, first scored run and safety gate verified
- [ ] G4 · Enabled extras verified or deferrals recorded
- [ ] G5 · Final evidence, release documents and submission status recorded

**Critical path** — A2 deploys and verifies the commerce foundation → G1 PASS → browser and MCP work proceed independently alongside B7 → integrated Genie approval → measured evaluations → optional features → release. A2 can continue local checks during a hosting outage. The missing deployment evidence keeps the gate open.

### Integration test sequence

Use one identified build and an isolated test database for each integrated run. Keep typed examples for development separate from measured deployment evidence.

1. **G1, A2 alone.** Start from clean PostgreSQL. Use the authenticated HTTP API for profile, search, cart, tracking and cancellation. Invoke the real preview and placement services from a private integration test with the same verified principal and database. Explicitly inspect the preview before simulating approval. Assert the stored result, cart revision, telemetry and owner isolation. This avoids adding a public checkout shortcut. Repeat through actual MCP at G2 and visible Genie approval at G3.
2. **G2, A3 → A2.** With a known open restaurant, use each independent protocol client to discover, select, add, preview, place, track and cancel. Change the cart after a preview, race two placement calls on a fresh preview and verify durable counts. Exercise the exact high-value boundaries separately under a controlled clock and synthetic prices.
3. **G3, A1 → A3 → A2.** In the integrated image ask for a spicy vegetarian dish under ₹300, within 30 minutes, without peanuts. Use an audited viable location and clock. Confirm the matching dish meets every filter. Try an ambiguous edit, resolve it, then edit after preview. Disconnect immediately after approving the refreshed preview. Reconnect and compare the browser receipt, MCP history and database. Expect one order and one committed event. Repeat with no match and verify an honest alternative or question with no unwanted write.
4. **G4–G5, all owners.** Verify each selected flag both on and off. Restore candidate settings, repeat the baseline on the served image, then repeat the public client checks and scored runs. Reopen the earliest affected gate on a regression. After a fix rerun its reproducer and dependent gates against the corrected revision. A blocking safety failure stops release.

For every gate, attach the environment, build and schema revisions, fixture or case IDs, commands, pass and failure counts, redacted evidence and the next owner. A1 verifies lint, type checks, Vitest, static export and Playwright. A2 verifies Ruff, Python typing, pytest, migrations and the container build. A3 verifies protocol compatibility, connector and scoring tests and measured trials. Record commands from the actual manifests at each owner's first active gate.

## Requirement traceability

| Source and obligation | Task owners | Proof |
| --- | --- | --- |
| M1 · §§1–2, §5 · Account, profile, address, browsing, recovery and MCP credential management | F1–F2, B3, I2 | G1 HTTP and token journeys, G2 browser proof, empty profile and invalid location |
| §§3, 4, 6–8 · Supabase Auth, RLS from day one, scoped administration, pgvector and optional reranking | B1–B4, B7–B9, F2–F4, I1, I4, I6 | G1 isolation, cosine and empty-table checks. G3 comparison, privacy and fallback tests. G5 re-audit. |
| M2 · §§2–3 · Seed IDs, nullable data, labels, city, same-dish filters, hours, spice, ratings, distance ETA | B2, B4, F3, I2 | Import audit and deterministic search examples |
| M5 · §§2–3 · Four diets, seven allergens and aliases, unknowns, price boundaries, one-order raise, strict rules and draft reset | B3–B5, I4, F2–F5 | Rejected writes, conflicting profiles, stricter request and typed cap tests |
| §§2–4 · Cart ownership, swaps, versions, restaurant replacement, discard, confirmation, expiry, high-value and replay | B4–B5, I2–I5, F3–F5 | G1 service transactions, G2–G3 client recovery |
| §§3–5 · Lifecycle, tracking and cancellation | B6, I3, F6 | Simulated clock boundaries and cancellation race |
| M3 · §4 · Public token, limits, all eight typed tools, additive operations, SDK, both protocol modes and errors | B1, B3–B7, I1–I3, I7 | Deployed Inspector and SDK evidence with two users |
| M4, streaming trace · §§2, 5–6 · Recommendations, multi-turn, one clarification, explicit assent, streaming, trace and accessible responsive UI | F1–F6, I4–I5, B7 | Browser recording or redacted test output and real turn traces |
| §§3–6 · Injection boundaries, credentials, budgets, privacy, provider failures, Docker and day-one telemetry | B1–B4, B7, I1–I5, F3–F6 | Redaction, provider outage, deduplication and SSE checks |
| M6 · §7 · Measured task success, violations, calls, latency, cost, repeated safety cases, failure repair | I6, I8, B7, F8 | Reproducible report, README results and walkthrough |
| §§2, 5–8 · Seven gated features, live checks, deferrals | F7, B8, I7 | Feature table below and G4 evidence |
| §§1, 7–8 · Public repo after unlock, documentation, migrations, reproducibility, final submission | B1, B9, F8, I8 | G5 release checklist and verified URLs |
| §9 · Production uptime, retention/deletion, product metrics, recipient and preference-warning decisions | B9 | Record post-submission decisions separately from assignment behavior. Strict allergies apply throughout. |
| DevSTD §§1–10 | All owners throughout | Single business layer, typed connectors, observable failures, tests and authorized Git actions |

## Optional work budget

Start each row only with core safety green. Time boxes are shared elapsed limits including integration, totaling 335 minutes. They are estimates with material delivery risk. Process in order. Protect the final run by deferring scheduling first, shared orders second. A failed live check leaves that flag off.

| Switch | Minutes | Live proof required |
| --- | ---: | --- |
| `ENABLE_HINGLISH` | 35 | A mixed-language order respects the same constraints and explicit consent. |
| `ENABLE_PREFERENCE_MEMORY` | 35 | A repeat customer gets a real history-based recommendation after current eligibility checks. |
| `ENABLE_LIVE_TRACKING` | 50 | Snapshot on open, transitions, five-minute refresh, reconnect and terminal stop. |
| `ENABLE_CONTEXTUAL_SUGGESTIONS` | 40 | Local time and city weather influence eligible choices, with stale weather fallback. |
| `ENABLE_SHARED_ORDERS` | 70 | Two users, guest privacy, host-only review, edit invalidation and revocation. |
| `ENABLE_VOICE` | 60 | Speech input, editable transcript, spoken answer, visible approval and fallback. |
| `ENABLE_MEAL_SCHEDULING` | 45 | Local window, exactly one dispatch, changed quote, timeout and cancellation. |

## Feasibility review and final checks

- Foundation-first moves browser and protocol work later than the PRD's original calendar. Re-estimate the remaining time at G1 using actual completion evidence. Keep the minimum eval run and release checks ahead of extras. Defer scheduling first and shared orders second if time runs short. Do not compress the dependency gates to recover a date.
- **TO VERIFY** A2 checks Fly.io, Supabase, public repository creation time, data redistribution rights and token traffic limits. A3 checks provider access and pricing, Inspector protocol support, grader field details and the remaining model budget. The human owner confirms official deadline and bonus scoring. These unknowns stay visible in the release notes.
- Avoid separate agent services, a separate vector database, an analytics warehouse, a generic plugin framework and independent per-agent schema copies. Use one backend, one database, existing provider adapters and normal test tooling. A2's independent foundation tests and the shared G1 examples prevent a circular dependency on completed UI.
- Final evidence must cover M1–M6 and engineering, including at least 25 supplied cases, a target of 85% success and zero hard violations. A1 supplies accessibility, reconnect and approval evidence. A2 supplies audited seed data, auth isolation, atomicity, simulator, Docker and deployment checks. A3 supplies protocol evidence, model and provider results, metrics and one observed failure with a same-case rerun. Report unresolved mismatches honestly. Record unverified checks and disabled extras explicitly.
