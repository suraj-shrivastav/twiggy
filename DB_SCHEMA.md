# Twiggy Genie database schema and access policies

**Proposed design · PRD v1.4 · Planning only.** This defines the application data for one Supabase PostgreSQL environment. It describes future tables and permissions. It makes no claim about the contents or settings of a live project.

[ER diagrams](ER_DIAGRAM.md) · [Glossary](GLOSSARY.md) · [PRD](prd.md) · [Architecture](ARCHITECTURE.md#database-access-and-identity) · [Flows](FLOW_DIAGRAMS.md) · [Foundation gate](docs/superpowers/plans/2026-12-22-twiggy-master.md#foundation-handoff)

## Scope and reading guide

**27 application tables** in private schema `twiggy`, plus one referenced Supabase-managed table, `auth.users`. The [RLS matrix](#row-level-security) covers every application table. The [verification checklist](#verification-and-rollout) distinguishes foundation requirements from subsequent work.

| Area | Tables | First required |
| --- | ---: | --- |
| [Identity and customer data](#identity-and-customer-data) | 6 | G1 |
| [Catalogue and vectors](#catalogue-and-vectors) | 5 | G1 |
| [Carts and diners](#carts-and-diners) | 4 | Three at G1. Invitations and guest behavior at G4 |
| [Checkout and orders](#checkout-and-orders) | 6 | G1 with scheduling extensions at G4 |
| [Genie and recommendations](#genie-and-recommendations) | 5 | G2–G3 |
| [Analytics](#analytics) | 1 | G1, extended when recommendations land |

### Conventions

- Each numbered heading is one table. Each field is required unless marked `?`. Types following grouped names apply to each. `id` is a generated UUID primary key unless the entry specifies another key. `→` identifies a foreign key to the target primary key unless noted. Timestamps are `timestamptz` in UTC. Local delivery and opening times use `Asia/Kolkata`. Created times default to the transaction clock. Update times change on writes. Versions begin at 1 and increase monotonically.
- `money` below means nonnegative bigint **paise**, never the PostgreSQL currency type. Use checked arithmetic. Ratings are decimal from 0 to 5. Quantities are positive integers. Minutes are nonnegative integers. Latitude and longitude are decimal degrees in their legal ranges. ID, price and timestamp formats at the API boundary follow [PRD §4](prd.md#required-tool-schemas).
- `diet` is veg, jain, eggetarian or nonveg. `allergen` is dairy, egg, gluten, peanut, shellfish, soy or tree_nut. Arrays are duplicate-free and contain no null elements. Normalize approved aliases first. Reject the entire request for an unknown exclusion. Profile choices and group exclusions use short arrays. Dish facts use a link table plus explicit coverage.
- `sealed` means encrypted private bytes with key version, readable only by the specified server operation. `digest` is a non-reversible verifier or fingerprint. Use opaque random credentials, runtime secret management and established libraries. Never copy Supabase passwords. Keep raw tokens, addresses, allergy data, audio, transcripts and vectors out of analytics and logs.
- Unique keys and primary keys imply indexes. Index referencing columns used for joins, policy lookups and parent deletes, reusing composite left prefixes. Additional access paths are listed by table. Use unique parent pairs such as (id, actor_id) and (cart_id, id) when enforcing same-owner or same-cart composite references. Fields named with an `_at` suffix or `window_start` and `window_end` are timestamps unless otherwise specified. Unless stated otherwise, referenced parents cannot be deleted while children exist. Archive catalogue rows and close historical records. [Retention](#retention-and-data-minimization) covers cleanup.

## Identity and customer data

**Managed dependency — `auth.users`.** Supabase owns signup, credentials, verification, recovery and refresh. Reference only its primary key `id`. Do not modify managed Auth tables or publish them through the app. See [Supabase user data guidance](https://supabase.com/docs/guides/auth/managing-user-data).

### 01 · actors

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `kind enum(customer, evaluator)`, `auth_user_id uuid? → auth.users` | A customer has exactly one verified Auth subject, unique across actors. An evaluator has none. Ownership everywhere else uses the actor ID. |
| `created_at`, `expires_at?`, `disabled_at?` | Evaluators expire with their 24-hour token. A disabled or expired actor cannot begin a new request. Index evaluator expiry for cleanup. |

### 02 · web_sessions

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `cookie_digest digest`, `csrf_digest digest` | Unique cookie verifier. One actor may have multiple sessions. Only authenticated web sessions can perform web-only actions. |
| `provider_session sealed?`, `created_at`, `expires_at`, `revoked_at?` | Server-held provider refresh state only as needed. Rotate on refresh. Index active sessions by actor and expiry. The private evaluation harness can establish a synthetic test session only outside public deployments. |

### 03 · mcp_tokens

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `session_id uuid? → web_sessions`, `kind enum(external, delegated, eval)` | Delegated tokens require a live same-actor parent session. External tokens belong to customer actors. Evaluator tokens belong to synthetic actors. |
| `token_digest digest`, `created_at`, `expires_at`, `revoked_at?` | Unique digest. Scope fixed to Twiggy MCP. Delegated lifetime ≤10 minutes and bounded by session expiry. Eval lifetime 24 hours. External lifetime configurable and finite. Index actor and expiry. Display external plaintext once. |

### 04 · eval_rate_hits

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `source_key digest`, `occurred_at` | Short-lived keyed pseudonym of the source IP from the trusted proxy. No plaintext IP or actor link. Index (source_key, occurred_at) and expiry by time. |

Serialize admission per source. Count admitted requests in rolling one-minute and one-hour windows, including admitted attempts with invalid payloads. Persist admission independently of profile creation. Reject over 30 per minute or 120 per hour with 429 and Retry-After. The isolated private environment may configure its own thresholds. Prune after the longest window. No public bypass.

### 05 · profiles

| Fields | Meaning and invariants |
| --- | --- |
| `actor_id uuid PK → actors`, `city text → cities`, `diet diet`, `allergens allergen[]`, `default_budget_paise money` | At most one profile per actor. Customer onboarding may be incomplete. Eval creation supplies a full profile. An empty array means no declared exclusions. |
| `version bigint`, `updated_at` | Profile changes trigger revalidation. Prior previews cannot authorize different profile terms. |

### 06 · addresses

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `city text → cities`, `label text`, `address_detail sealed` | A label is a safe alias such as Home. Precise address stays server-side except for the authenticated customer UI. |
| `lat, lng decimal`, `location_source enum(saved, locality_anchor, synthetic)`, `is_default bool`, `version bigint`, `created_at`, `updated_at`, `archived_at?` | At most one nonarchived default per actor via partial uniqueness. Check current serviceability at review and commit. Archive instead of removing a referenced address. |

A fresh valid evaluator request creates its actor, profile, synthetic destination, personal draft, owner membership and token in one transaction. Invalid input creates none of those records. A browser may browse by city before saving an address.

## Catalogue and vectors

### 07 · cities

| Fields | Meaning and invariants |
| --- | --- |
| `name text PK`, `anchor_lat, anchor_lng decimal`, `timezone text` | Seed Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune. Approved anchors support city-only ETA, synthetic destinations and city-level weather. Record coverage against a fixed clock. |

### 08 · restaurants

| Fields | Meaning and invariants |
| --- | --- |
| `id text PK`, `city text → cities`, `name, cuisine text`, `rating decimal`, `price_band smallint` | Preserve R001–R120. Price band 1–4. Use reviewed display labels or generic labels derived from IDs. Index (city, cuisine, rating, id). |
| `lat, lng decimal?`, `opens_at, closes_at time?`, `is_open bool`, `fallback_prep_minutes int?`, `active bool`, `updated_at` | Coordinates and hours each form a pair. Missing hours block checkout. Support overnight service. Explicit closure wins. Use verified fallback prep only. |

Keep supplied narrative descriptions in the protected seed files, outside application result types and embedding inputs. Keep import validation reports as sanitized build evidence.

### 09 · dishes

| Fields | Meaning and invariants |
| --- | --- |
| `id text PK`, `restaurant_id text → restaurants`, `name text`, `price_paise money`, `rating decimal`, `available bool`, `updated_at` | Preserve D0001–D3000. Keep unique (restaurant_id, id) for line integrity. Index available dishes by restaurant, price and ID. |
| `veg_type enum(veg, egg, nonveg)?`, `jain_friendly bool?`, `spice_level smallint?`, `prep_minutes int?` | Spice 0–5 (0 means no heat, null means unknown). Unknown facts cannot satisfy dependent filters. Unknown diet class fails eligibility. |
| `allergen_coverage enum(known, unknown, invalid)`, `embedding_input_hash digest?` | A known empty list differs from missing or invalid data. A null hash excludes unreviewed input from embedding. |

### 10 · dish_allergens

| Fields | Meaning and invariants |
| --- | --- |
| `dish_id text → dishes`, `allergen allergen` | Composite PK (dish_id, allergen). Reverse index (allergen, dish_id). Only known complete coverage and zero matching rows prove the absence of an active exclusion. |

Import coverage and links atomically. A failed normalization cannot silently become a safe empty set. Foreign keys prevent orphaned links. No semantic matching determines allergen safety.

### 11 · dish_embeddings

| Fields | Meaning and invariants |
| --- | --- |
| `dish_id text → dishes`, `model_revision text`, `dimensions int`, `input_version text`, `input_hash digest` | Composite PK (dish_id, model_revision). Derive model_revision from the stable provider label, model ID, pinned revision and vector length. Require a positive dimensions value matching that identity. Index model revision for coverage audits. |
| `embedding vector`, `refreshed_at` | pgvector, finite and nonzero. Validate actual length and compare only same-model, same-dimension, fresh vectors. Upsert changed input hashes. |

Use [pgvector exact search](https://github.com/pgvector/pgvector#querying) over the eligible shortlist. Test storage with synthetic vectors at G1. The normal seed requires no embedding key. The [OpenAI-compatible connector](ARCHITECTURE.md#openai-compatible-ai-services) supplies both dish and query vectors. Stage a changed vector space under its own model_revision. Compare only matching revisions, even when dimensions match. Enable semantic ranking only after the comparison in PRD §7. Retain the current structured order on incomplete coverage, outage or disabled feature. Never persist customer query vectors.

## Carts and diners

### 12 · carts

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `owner_id uuid → actors`, `restaurant_id text? → restaurants`, `kind enum(personal, shared)`, `state enum(active, discarded, ordered)` | A partial unique index limits active personal drafts to one per owner. Shared drafts require a fixed restaurant. A personal draft can be empty and unbound. |
| `version bigint`, `max_total_paise money?`, `cap_source enum(typed, button, tightened)?`, `group_exclusions allergen[]` | Null cap uses the current profile default. A higher cap requires authenticated typed intent or explicit button approval. A tool may only tighten. Only the host controls shared budget raises. Group exclusions are empty for personal drafts. |
| `created_at`, `updated_at`, `closed_at?` | Each successful edit or constraint change advances version. Unique (id, owner_id) and (id, restaurant_id) support consistency checks. Index owner, state and updated time. |

### 13 · cart_memberships

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `cart_id uuid → carts`, `actor_id uuid → actors`, `role enum(host, guest)`, `joined_at`, `ended_at?` | Each active cart includes its owner as the one active host. Personal carts have no guests. Partial unique indexes enforce one active host per cart and one active membership per cart and actor. Index active (actor_id, cart_id). |
| `draft_diet diet?`, `excluded_allergens allergen[]`, `max_eta_minutes int?` | Private temporary diner constraints. Intersect with the current profile and group restrictions. Use the most restrictive applicable ETA for a whole delivery. Do not expose another member's fields. |

Use membership IDs to identify diners without exposing customer IDs. Validate host identity on creation and prevent host reassignment. Create the personal host membership in G1 to avoid migrating existing lines when groups launch.

### 14 · cart_invites

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `cart_id uuid → carts`, `code_digest digest`, `created_at`, `revoked_at?` | Unique secret verifier. At most one nonrevoked invite per active shared draft. Return the raw link to its host only when issued or rotated. Joining requires a signed-in customer. |

Lock the draft when joining, rotating, revoking or removing a guest. Existing members remain on invite revocation. Removal ends membership and removes that guest's lines atomically. Reject a removed membership's reads and writes. Rotate the link as well if rejoining via the old code must be prevented.

### 15 · cart_items

| Fields | Meaning and invariants |
| --- | --- |
| `cart_id uuid → carts`, `membership_id uuid → cart_memberships`, `restaurant_id text → restaurants`, `dish_id text → dishes`, `quantity int`, `updated_at` | PK (membership_id, dish_id). Index cart_id. Composite references (cart_id, membership_id), (cart_id, restaurant_id) and (restaurant_id, dish_id) enforce the same draft and restaurant. Require active membership at mutation. |

Compute totals, prices, blockers and ETA from current facts. Never use a cached cart total to authorize payment. Removing all editable lines preserves restrictions. Discard closes the personal draft and creates a clean one. A rejected external write leaves constraints and lines untouched. A verified Genie constraint update commits independently before a subsequent add. Handle a restaurant change by removing old lines, rebinding and inserting replacements within one transaction after consent.

## Checkout and orders

### 16 · order_confirmations

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `owner_id uuid → actors`, `cart_id uuid → carts`, `cart_version bigint`, `address_id uuid → addresses`, `address_version bigint` | Internal record ID. Enforce the same owner for the cart and address. A customer-facing confirmation ID is a separate opaque credential. |
| `target_order_id uuid? → orders`, `expected_revision int?` | Both null on initial checkout. Both required for reapproval of the same owner's ACTION_REQUIRED order. Match original cart and latest approved revision. |
| `snapshot sealed`, `snapshot_digest digest`, `total_paise money`, `confirmation_digest digest`, `challenge_digest digest?` | Unique confirmation digest. A challenge is bound to this preview only. Freeze the complete priced quote and eligibility dependencies. |
| `state enum(pending, challenged, consumed, invalidated, expired)`, `created_at`, `expires_at`, `challenged_at?`, `consumed_at?` | Five minutes from issue. A challenge does not extend this. Partial uniqueness for live initial previews per cart and live reapprovals per target order. Invalidate earlier rows under lock before inserting. Index expiry and owner. |

The versioned snapshot includes restaurant, diner-attributed items with quantity and unit price, fees and totals, destination, diner profile revisions and constraints, menu facts needed for validation, ETA and optional requested window. Protect it as private data. Compare all material facts again at commit. Do not reject a quote solely because the clock has advanced by a few seconds within the validity window. Always recheck operating status.

### 17 · orders

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `owner_id uuid → actors`, `cart_id uuid → carts`, `restaurant_id text → restaurants` | One order per completed draft via unique cart_id. Enforce owner and restaurant consistency. A new personal draft has a new ID. |
| `status order_status`, `created_at`, `updated_at`, `placed_at?`, `next_action_at?`, `action_deadline_at?` | Indexed (owner_id, created_at, id) and partial due queue (next_action_at, id) for nonterminal orders. An immediate order has placed_at at commit. A scheduled one has no placement timestamp until dispatch. |

Status values are PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED, CANCELLED, SCHEDULED and ACTION_REQUIRED. Store the next due timestamp in the order row so a worker can recover after restarts. Derive cancellation eligibility from current reconciled status.

### 18 · order_revisions

| Fields | Meaning and invariants |
| --- | --- |
| `order_id uuid → orders`, `revision int`, `confirmation_id uuid → order_confirmations`, `approved_at` | PK (order_id, revision). Unique confirmation_id references the internal record. Revision 1 starts the order. On reapproval append the next revision under the order lock. Highest approved revision supplies current terms. |
| `restaurant_name text`, `destination sealed`, `constraints sealed`, `subtotal_paise, fees_paise, total_paise money`, `eta_minutes int?` | Immutable approved snapshot. Sum lines to subtotal. Total equals subtotal plus fees. Current simulator fees are zero. |
| `window_start?`, `window_end?`, `dispatch_at?` | All absent for immediate orders. Scheduled terms specify a 30-minute window and dispatch at start minus quoted ETA. Require verified ETA and a future dispatch for a new schedule. |

A consumed confirmation maps to exactly one historical revision and thus one order. On first approval the confirmation's target order is null. On reapproval the target must be this order. Match actor and cart for both paths. The optional back-reference from confirmations to orders can be added after both tables exist. No circular insert is needed.

### 19 · order_items

| Fields | Meaning and invariants |
| --- | --- |
| `order_id uuid`, `revision int`, `line_no int`, `dish_id text → dishes`, `membership_id uuid → cart_memberships` | PK (order_id, revision, line_no). Composite FK (order_id, revision) → order_revisions. Check that the diner belongs to the source draft and dish to the restaurant. Membership is historical after checkout. |
| `dish_name text`, `quantity int`, `unit_price_paise money`, `line_total_paise money` | Immutable name and price. Line total equals quantity times approved unit price. Index dish_id for history analysis. |

### 20 · order_events

| Fields | Meaning and invariants |
| --- | --- |
| `order_id uuid → orders`, `seq bigint`, `status order_status`, `at timestamptz`, `reason_code text?` | PK (order_id, seq). Allocate the next sequence under the order lock. Append one event per actual transition, including the initial state. Use safe reason codes. |

Reconcile due states under lock on reads, worker runs and cancellation. Immediate offsets are 2, 5, 10 and 16 minutes. Cancellation is allowed before preparation, and before scheduled dispatch. DELIVERED and CANCELLED are terminal. For scheduled fulfillment deliver no earlier than the later of placement plus 16 minutes and window start. A material change at dispatch enters ACTION_REQUIRED and sets a deadline at the earlier of 30 minutes later or the original window start. A newly approved valid window updates the same order via a new revision. Timeout cancels it. No periodic SSE heartbeat writes a fake transition.

### 21 · idempotency_results

| Fields | Meaning and invariants |
| --- | --- |
| `actor_id uuid → actors`, `operation text`, `key_digest digest`, `request_digest digest` | PK (actor_id, operation, key_digest). Fingerprint the normalized payload. Same key with changed payload yields IDEMPOTENCY_CONFLICT. |
| `result sealed`, `created_at`, `expires_at?` | Store the authorized operation outcome in the same transaction as its effect. Preserve replay material for the supported retry period. Never store raw secrets in JSON logs. Index pending cleanup by expiry. Record no expiration for successful order placement results while the order remains available. |

Serialize same-key requests before mutation and read the committed result again after waiting. Check current identity and resource access before replay, especially after group removal. Replaying a response never revives an expired credential. Keep owner recovery by consumed confirmation while the order exists, independent of the replay cache. Return CONFIRMATION_CONSUMED with the original order ID on unkeyed owner retry. Foreign requests behave as unknown IDs.

### Atomic checkout boundary

1. Resolve the caller and retry key. Lock the draft and applicable order, confirmation and eligibility records in a consistent order. Reload the snapshot dependencies within that transaction.
2. Reject missing, expired, invalidated, stale or foreign credentials. At exactly ₹2,000 normal approval suffices. Above it, the first call records the challenge and replay result with zero new orders. The next call requires the same confirmation and valid challenge.
3. On a successful initial checkout, consume credentials, write the order, revision, items and first event, clear lines, advance and close the draft, end memberships and revoke invites. Create a fresh personal draft when the ordered draft was personal. Record the business event and idempotency result in the same commit.
4. On scheduled reapproval, lock the existing order and validate its pending revision and deadline. Read historical diner references and current safety facts through the trusted validation path. Never clear a customer's newer cart or create another order. On any failure roll back the entire mutation.

## Genie and recommendations

### 22 · conversations

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `created_at`, `updated_at`, `closed_at?` | Owner-scoped thread. Index actor and last update. An old thread never overrides current commerce state. |

### 23 · chat_turns

| Fields | Meaning and invariants |
| --- | --- |
| `actor_id uuid → actors`, `turn_id uuid`, `conversation_id uuid → conversations`, `ordinal bigint` | PK (actor_id, turn_id) using the stable client turn ID. Unique (conversation_id, ordinal). Composite FK ensures same conversation owner. |
| `input_digest digest`, `context sealed?`, `operation_refs sealed?`, `safe_result sealed?`, `last_seq bigint` | Typed, minimal conversational context, planned write keys and resumable result. Persist a write reference before dispatch. Reject a duplicate turn with different input. No chain of thought, raw audio or raw tool payloads. |
| `state enum(pending, completed, failed)`, `trace_id text`, `created_at`, `finished_at?` | Recovery reads the saved result and refreshes live state. Stream deltas and keepalives are transient. |

### 24 · approval_prompts

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `conversation_id uuid → conversations`, `offered_turn_id uuid`, `answered_turn_id uuid?` | Both turn references use (actor_id, turn_id) → chat_turns and must belong to this conversation. A response is a distinct later turn. Unique (actor_id, answered_turn_id) for answered prompts prevents one turn from approving two steps. |
| `confirmation_id uuid → order_confirmations`, `step enum(review, high_value)`, `display_ref_digest digest`, `credential_bundle sealed?` | Unique display verifier. Link to a same-owner confirmation and its snapshot. The controller temporarily retains credentials to call MCP. The browser gets a display reference only. |
| `state enum(active, processing, answered, declined, retired)`, `created_at`, `expires_at` | One current active or processing prompt per conversation. Unique (confirmation_id, step). Retire on edits, supersession, expiry or decline. A challenged checkout gets a new step and reference. |

Compare and claim the current step atomically. A disconnect during processing reconciles the recorded operation key. The server checks a button or allowlisted user reply against the exact visible step. A model proposal never approves. External MCP clients own their human-facing approvals and use the same commerce confirmation rules without a Genie prompt row.

### 25 · recommendation_sets

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `turn_id uuid?`, `created_at` | Optional composite (actor_id, turn_id) → chat_turns. A set can also originate from a non-chat surface. Index owner and creation time. |
| `ranking_version text`, `mode enum(structured, hybrid)`, `model_revision text?`, `fallback_code text?` | Server-issued recommendation ID and reproducible ranking metadata. Maintain model revision as a historical value even after embedding rotation. |

### 26 · recommendation_items

| Fields | Meaning and invariants |
| --- | --- |
| `recommendation_id uuid → recommendation_sets`, `dish_id text → dishes`, `rank int` | PK (recommendation_id, dish_id), unique (recommendation_id, rank). One-based position. Publish a nonempty set with its items atomically. A ranked item is only an impression after actual display. |

## Analytics

### 27 · analytics_events

| Fields | Meaning and invariants |
| --- | --- |
| `id`, `actor_id uuid → actors`, `occurred_at`, `environment, surface text`, `is_eval bool` | Opaque actor, server-set source and environment. Index (actor_id, occurred_at) and (event_type, occurred_at). Exclude evaluation traffic from personalization. |
| `event_type enum(search, impression, add, swap, preview, order)`, `operation_id uuid`, `result_count int?` | Stable operation ID across retries. One business event per actor, operation and type for non-impressions. Search requires a nonnegative count. |
| `recommendation_id uuid? → recommendation_sets`, `dish_id text? → dishes`, `rank int?`, `cart_id uuid? → carts`, `order_id uuid? → orders` | Composite FK (recommendation_id, dish_id) → recommendation_items when both are present. Impression requires a same-owner set and matching dish and rank. Partial unique (recommendation_id, dish_id) for impressions only. Validate optional attribution against the actor's eligible context. |

A2 validates the browser's impression against the stored set, dish and rank. Persist each visible item once. A cart event must match the authenticated editor's active membership at the time of mutation. A placed order belongs to its host. Link conversions through the recommendation context and cart ID. Reconstruct preference signals from prior owned orders and confirmed actions. Keep operational traces, provider latency and cost in redacted logs and eval reports, outside customer records.

### Cross-table checks

| Rule | How to enforce it |
| --- | --- |
| Same owner throughout | Use composite FKs for token and parent session, preview and draft, preview and address, order and draft, thread and turns, prompt and confirmation, and attributed event and recommendation set. The dependent owner must match the parent actor. |
| One active personal draft and host | Partial unique indexes set upper bounds. Create the paired cart and host in one operation. A deferred integrity check verifies that every active draft has exactly one host matching its owner. |
| One priced order history | Verify revision 1, at least one priced line per revision and the initial event before committing checkout. Lock the order before assigning revision or event numbers. Enforce revision and event append-only permissions. |
| Active approval | Enforce one active or processing prompt per conversation and one live offer per target. Retire prior rows under lock. Check actual expiry on every use even if cleanup has not run. |
| Shared privacy | Validate every member's current eligibility through a restricted operation. Only return the current user's own restrictions and group-wide facts. Protect destination, private guest constraints and other diners' account IDs. |

## Row-level security

### Enforcement model

- Enable and force RLS for all 27 tables in the migration that creates each one. Keep `twiggy` outside exposed Supabase Data API schemas. Revoke schema and table access from PUBLIC, anon and authenticated clients. No runtime path uses a table owner, superuser, service-role key or BYPASSRLS. Separate Alembic administration from normal traffic. See [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) and [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).
- FastAPI verifies the web session or scoped bearer, resolves one active actor and binds that ID using [transaction-local context](https://www.postgresql.org/docs/current/sql-set.html) for each database transaction. Direct asyncpg connections do not inherit Supabase browser sessions. Missing, blank, invalid, disabled or expired actors get no customer rows. Rebind for each new transaction, stream read and retry. Never accept an actor or database role from a tool or browser. The server controls this context. It cannot protect against arbitrary SQL run by the trusted application itself.
- RLS filters rows. Column grants, restricted procedures, typed projections and commerce checks still enforce permissible fields and actions. For example, a guest sees safe cart lines without another diner's actor ID or allergy profile. No caller may change primary keys, ownership, parent IDs, role, price snapshots or authorization fields through a general update.
- Policy names follow `<table>_<role>_<operation>`. Apply **USING** to selected, updated and deleted existing rows, and **WITH CHECK** to inserted or updated proposed rows. For updates check both sides plus the allowed transition. Use explicit grants per command. An omitted operation or unsatisfied predicate denies access. Avoid permissive policies whose union widens another role. See [CREATE POLICY semantics](https://www.postgresql.org/docs/current/sql-createpolicy.html).
- Use specialized non-login roles for restricted operations. Expose narrowly scoped routines only to the calling server role where needed. No general ability to assume privileged roles. For definer routines restrict execute permissions, fully qualify targets, fix a trusted search path, validate actor and arguments, and avoid dynamic SQL. Use a nonrecursive membership lookup under a dedicated role that can only answer the current actor's membership question. [PostgreSQL function security](https://www.postgresql.org/docs/current/sql-createfunction.html)

**Implementation decision (2026-12-22, B2).** The runtime logs in as `twiggy_app`, which holds no table privileges. Each transaction assumes exactly one non-login capability role (`twiggy_actor`, `twiggy_identity`, `twiggy_limiter`, `twiggy_checkout` or `twiggy_worker`) with `SET LOCAL ROLE`, chosen by server code and never from request input. This reads "no general ability to assume privileged roles" as: none of these roles is privileged or bypasses RLS, and only this fixed set can be assumed. It is not a defence against arbitrary SQL run by the application itself.

**Implementation decision (2026-12-25, round trips).** Two changes to how the role is set; the set of roles and their grants are unchanged.

- A transaction opens with one message: `BEGIN` with its isolation level, then `set_config` for `lock_timeout`, `role` and `twiggy.actor_id`, all local to the transaction. This has the same effect as `SET LOCAL ROLE`. The role comes from the fixed `Role` enumeration and the actor from a UUID parsed by server code, never from request input.
- A second pool of two connections holds `twiggy_identity` for the life of each connection and runs in autocommit. Only `Database.identity_row` uses it, and only to read one session or bearer credential in one round trip. No other code can reach this pool, and `twiggy_identity` still holds only the grants in the matrix below. Every write and every other read still runs in a transaction that assumes exactly one role.

### Role and operation matrix

This matrix defines proposed policy behavior, not executable SQL. **R** reads, **I** inserts, **U** updates, **D** deletes. **Own** means the current verified actor matches the owner directly or through the named parent. **Member** means current active membership in the specified active cart. Privileged operations below are exhaustive exceptions, subject to the [specialized scopes](#specialized-scopes). No browser role has these privileges. The shorthand RIU means three permitted command types, each limited by the stated predicate. Role names describe logical capabilities. Use narrow function and column grants so the runtime cannot exercise their union directly.

| Table | Actor-scoped reads | Actor-scoped writes | Restricted operations |
| --- | --- | --- | --- |
| actors | Own active identity | None | Identity RIU for verified subject or fresh evaluator. Cleanup U disables expired identities |
| web_sessions | No direct app read | None | Identity RI for verified subject or exact cookie lookup. U only of provider data and revocation. Cleanup D expired or revoked sessions |
| mcp_tokens | Identity projects own metadata only | Identity issues or revokes own scoped token | Identity RIU for exact credential or authorized issuance. Cleanup D expired tokens |
| eval_rate_hits | None | None | Limiter RI for current source and window. Cleanup D old hits |
| profiles | Own | Own IU for validated editable fields | Identity I for bootstrap. Validation R limited to involved diners |
| addresses | Own | Own IU including archive | Identity I for evaluator. Validation R only for bound delivery destination |
| cities | Active actor R | None | Seed RIU. Validation R for ETA |
| restaurants | Active actor R of approved fields | None | Seed RIU. Validation R current order candidates |
| dishes | Active actor R of approved fields | None | Seed RIU. Validation R candidate facts. Refresh R of reviewed input |
| dish_allergens | Actor R via readable dish | None | Seed RIUD for imported dish. Validation R for eligibility |
| dish_embeddings | None | None | Rank R for eligible candidates. Refresh RIUD for current catalogue |
| carts | Own personal or member-safe shared view | Own personal I. Owner U restricted draft operations | Group RIU for authorized membership and version changes. Checkout RU own draft |
| cart_memberships | Own active membership. Host receives guest membership handles only | Owner I own host row. Member U own temporary constraints | Group RIU for membership lifecycle. Checkout RU for ending memberships. Validation R for diners bound to this cart or scheduled order |
| cart_invites | Host receives state only | None directly | Group RIU for host issuance, rotation and revocation or exact code lookup. Checkout RU closes invites |
| cart_items | Member R of group-safe lines or own personal lines | Member IUD own lines on active cart only | Group RD for removal or leave. Checkout RD to consume all lines. Validation R for exact draft |
| order_confirmations | None directly | None directly | Checkout RIU same owner and permitted cart or reapproval target. Group U invalidates only an edited cart's live preview. Cleanup U expires pending records |
| orders | Own only | None directly | Checkout RIU own order. Lifecycle RU for authorized cancellation, reconciliation or due work |
| order_revisions | Own via order | None directly | Checkout RI append to owned order. Lifecycle R for due order |
| order_items | Own via revision and order | None directly | Checkout RI for the approved revision. Lifecycle R for due order |
| order_events | Own via order | None directly | Checkout RI initial state or reapproval. Lifecycle RI actual transition |
| idempotency_results | None directly | None directly | Replay RI own actor, operation and key after access check. Cleanup U clears the expired result and keeps the key and fingerprint |
| conversations | Own | Own IU to start or close | No shared conversation access |
| chat_turns | Controller R own conversation | Controller IU own turn, restricted state transitions | No other role |
| approval_prompts | Controller R own thread and confirmation | Controller IU same owner, visible step and conversation | Cleanup U retires expired prompts and clears secret bundle |
| recommendation_sets | Own | Server I for same actor and optional owned turn | Reporting R restricted metadata |
| recommendation_items | Own via set | Server I for same set and validated dish | Reporting R for attribution |
| analytics_events | No customer event feed | Server I only for verified actor and source event | Reporting R through reduced aggregate or own preference projection |

### Specialized scopes

1. **Identity and limiter.** Pre-authentication access is possible only through an exact credential verifier, verified Supabase subject, bounded synthetic issuance or the rate limiter. No identity enumeration. Bootstrap the actor before writing its dependent rows under the new actor. Limit refresh and revocation to the same subject. A delegated bearer cannot outlive a revoked parent.
2. **Group.** The member lookup returns only a boolean or authorized handle. Grant guest join through exact active code verification. Only the host can rotate, revoke or remove. A guest can leave with their own lines. A controlled operation advances cart version and invalidates outstanding review after any guest edit. Give the group operation permission to invalidate only the matching cart's live confirmation through checkout, without reading a credential. Return SHARED_ITEM_BLOCKED for another diner's conflict.
3. **Validation.** Only the specific cart's members or the diners and destination on an approved order can be checked. Limit the result to eligibility, totals, ETA and safe reason codes. Nested validation runs on behalf of commerce, checkout or the due worker and can check historical membership references for scheduled dispatch. Never provide a general foreign-profile lookup.
4. **Checkout, replay and controller.** Scope to the owner and operation. Group checkout requires the active host. Reapproval requires the original owner and existing eligible order. Checkout can read the scoped draft through validation and invoke the owner draft creation path. A membership change invalidates the bound version even if the prompt has not been retired yet. Keep secrets confined to the trusted server and return safe projections only.
5. **Lifecycle.** Lock only a due nonterminal order or an authorized owned order under reconciliation. Revalidate scheduling through validation. Allow status, timing and event writes only. A worker cannot checkout, alter an approved price, change an owner or browse personal accounts. Every SSE subscription rechecks ownership.
6. **Seed, rank and refresh.** Separate maintenance writes from actor requests. Seed reads and updates catalogue data. The ranker requires an actor and revalidated eligible IDs. Refresh reads reviewed input only and writes the corresponding dish vectors. Clean stale vectors through refresh privileges. No customer data is available to either batch job.
7. **Reporting and cleanup.** Reporting excludes evaluator traffic from preferences. Aggregate reports omit raw identities. Cleanup uses record expiry and a bounded batch. It has no general browsing or cross-user mutation permission.

## Retention and data minimization

Archive addresses and catalogue entries referenced by order history. Keep immutable approved terms even when menu prices change. Revoke credentials on expiry, purge replayable secret material at the end of its useful lifetime and remove expired evaluator sessions. Reconcile foreign keys before any account erasure. An Auth subject cannot be removed while referenced. Define a deliberate erasure workflow before enabling account deletion. Define retention and anonymization periods for customer orders, chat context, evaluator records, telemetry and backups before taking real orders.

No extra database is required for vectors. No persistent tables are planned for raw voice, customer query vectors, individual stream fragments, weather responses, model reasoning, migrations managed by Alembic, or source eval fixtures. City-level weather can use an expiring cache. Scheduling uses the orders due queue. Preference memory starts with owned history. Infrastructure and Supabase-managed metadata remain outside this inventory.

## Verification and rollout

| Gate | Evidence required |
| --- | --- |
| G0–G1 · A2 only | Confirm project and privileges once authorized. Rehearse Alembic on a clean database. Audit 21 foundation tables, grants and forced RLS. Verify 6 cities, 120 restaurants, 3,000 dishes, stable IDs, unknown metadata, duplicate-free re-import, synthetic cosine ranking and empty-vector fallback. |
| G1 · Isolation | Use actual restricted roles with two Supabase customers and two evaluator actors. Exercise own success, foreign denial, missing and expired context, forged parents, unauthorized insert/update/delete, client Data API denial and same-connection reuse after commit and rollback. Verify every pre-authentication exception is bounded. |
| G1 · Commerce | Test blocked diet/allergy, rejected versus persisted constraints, amount boundaries, stale version, invalid challenge, confirmation expiry, key conflict, concurrent placement, rollback, repeated event delivery, restart and cancellation exactly at five minutes. Verify a single order, revision and business event. |
| G2–G3 | Add the five Genie and recommendation tables with policies. Test duplicate turns, two active tabs, unauthorized prompt and set access, client disconnect after commit, duplicate impressions and structured search fallback. Recheck through REST and both MCP modes. |
| G4 | Add invitations and enable guest policies only with the group feature. Test member removal, cross-diner privacy and denied guest checkout. Exercise changed scheduled quotes, a single dispatch after restart and no delivery before the window. |
| G5 | Audit all deployed tables and role grants again. Test disabled paths, recovery and backups. Record unverified controls and disabled features. No development administration credential may be part of the application image. |

**Open decisions.** Confirm project-specific roles, extension schema, Auth settings, external token lifetime, retention periods, provider and model dimension before their respective release gates. Table boundaries and role names here are design decisions. They have not been applied to Supabase.

**Demo assumption (2026-12-22):** the seed has no dish stock field, so every imported dish starts as available.
