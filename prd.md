# Twiggy Genie — Product Requirements Document

**Version** 1.4 · **Status** Specification only. Public contract freeze follows deployed compatibility checks. · **Date** 22 December 2026

## 1. Product and release scope

Twiggy Genie lets a customer discover, build, place, and track a food order in Twiggy’s web chat or through a compatible external MCP assistant. Both surfaces use the same authenticated commerce tools and the same user-owned cart. A customer can ask for “something spicy under ₹300 that arrives in 30 minutes, no peanuts, I’m vegetarian,” review a matching cart, and decide whether to order it.

The release covers Twiggy’s six dataset cities and simulates order fulfillment. Checkout shows the payable demo total and labels the order as simulated. Payment processing, restaurant POS integrations, courier dispatch, and live route estimates are outside release scope.

One builder has four build days, 21–24 December 2026, with Friday 25 December as the assumed submission date and final verification buffer. The graded assignment comes first. Core work is worth 100 points, with up to 30 additional points for working bonus features. The grader connects to deployed MCP for 15 hidden ordering tasks, including allergen, budget and injection traps. All features below remain in scope in the priority order in §8.

| Priority | Deliverables |
| --- | --- |
| Release baseline | Built-in Supabase Auth, profile management, Supabase PostgreSQL with row-level security (RLS) and pgvector from day one, seeded Commerce API, authenticated remote MCP, Genie text ordering, streaming responses and readable tool activity, a live cart, preview and confirmation, simulated tracking and cancellation, reproducible evals, and a public deployment and repository. |
| Product features and graded extras | AI recommendations are part of the Genie text slice. After core safety passes, time-box Hinglish first among the bonuses, followed by preference memory, five-minute live tracking, time and weather suggestions, shared orders, and voice. |
| Last in build order | Meal scheduling, after voice. If the four-day build slips, defer scheduling first and shared orders second. |

## 2. Customer journey and conversation rules

1. **Set up.** A customer can sign up, sign in, sign out, and maintain a delivery address, supported city, diet, allergens, and default budget. The city supports browsing before a delivery address is set. Checkout requires a serviceable saved address.
2. **Describe the meal.** Genie uses the authenticated profile and the current request. A recommendation request stays read-only. When the user asks to build a cart or order and gives enough direction, Genie can select a matching dish and prepare the cart. If any required detail is ambiguous, Genie asks one focused question per turn and leaves the affected cart unchanged until resolved.
3. **Adjust the cart.** “Make it two” sets the identified line’s total quantity to two. If multiple lines are plausible, Genie names the choices in one question. “Swap the paneer for something less spicy” finds a compatible item using the structured spice level and atomically replaces the line. If the swap fails, the original cart is preserved. A change that would clear dishes from another restaurant requires the user’s explicit agreement.
4. **Review and approve.** Genie displays the authoritative preview with the restaurant, dish quantities, line amounts, charges, total, delivery address, estimated ETA, active constraints and expiration. It accepts the Confirm button or a standalone `yes`, `confirm`, `place the order`, or `haan` reply to the active approval step, after trimming whitespace, folding case and stripping terminal punctuation. “Yes, but make it two” requests an edit and requires a new preview. A decline, unclear reply, silence, or answer to another question cannot authorize placement. Above ₹2,000, Genie presents the exact total again and waits for a separate affirmative action after that prompt.
5. **Track or cancel.** Genie reports an order ID only after successful placement. The customer can view the latest simulated status and timestamp, and request cancellation while the order is eligible. If more than one order is a plausible referent, Genie asks which one.

When no option meets the request, Genie explains the binding constraint when known and offers a relevant choice, such as approving a higher one-order budget or starting a new draft with a different ETA. Diet and allergy restrictions carry forward within the draft, and profile restrictions still apply to a new draft.

| User intent or state | Genie response |
| --- | --- |
| “What’s good under ₹300?” | Recommend eligible options within the order-level budget. Keep the cart untouched. |
| Clear request to order an eligible item or adjust one identified line | Apply the requested cart mutation. Show the updated cart and the active constraints. |
| Multiple plausible referents, unclear cap scope, missing destination or unmatched safety phrase | Ask one focused question. Keep the affected cart unchanged until resolved. |
| User explicitly types a different whole-order budget | Apply it to this draft through the authenticated Genie controller. |
| Other restaurant, an amount Genie proposes, or unavailable requested dish | Explain the conflict and request the relevant user choice. Keep the existing cart until the change is authorized. |
| User wants to abandon the draft's ETA or another temporary restriction | Offer the signed-in Discard draft control, which starts a fresh personal cart. |
| Exact affirmative reply to the visible active checkout prompt | Advance one approval step. An edit, extra instruction, stale reply or ambiguous response never places an order. |

### Committed product features

| Feature | Customer experience and acceptance |
| --- | --- |
| AI recommendations | Suggest suitable dishes and explain the match using the request, profile, price, ETA, cuisine and spice level. Use the customer's own past orders when relevant, such as “your usual,” after checking current safety, price and availability. When semantic search is enabled, a soft preference such as “something comforting” can change the order of eligible suggestions. A first-time customer gets recommendations from the catalogue and profile. A changed profile immediately rules out incompatible favorites. |
| Live streamed updates | Send the latest authoritative status to Genie chat when an order is opened and every five minutes while it is active, even if the status is unchanged. Push status transitions as they happen. Show the last verified time, restore the latest state on reconnect, and stop periodic updates after a terminal status. The text chat stream continues to deliver model and tool activity as it happens. |
| Time and weather suggestions | Use local time and current city weather to rank eligible dishes when relevant. Explain the connection using verified weather data and known dish facts. Use city-level location and return normal catalogue ranking when data is stale or unavailable. Diet, allergens, budget and ETA remain hard filters. |
| Hinglish | Recognize everyday Hinglish food requests and ingredient aliases. Reply in the user's chosen language while preserving the same typed constraints and review flow. |
| Shared orders | A host starts a single-restaurant group cart and invites signed-in guests by a revocable link. Guests can add or edit their own items. The host’s whole-order budget caps the shared total. Validate each line against its diner's profile and group exclusions. The host can remove a guest and their lines atomically, and guests can leave with their own lines. Changes invalidate the preview. Only the host can confirm. Guests see generic messages for other diners' rejected items and cannot see their profile, allergy details or address. |
| Meal scheduling | Accept requests such as “schedule dinner for tomorrow at 7 pm.” Show the resolved local date and estimated delivery window in the preview, and ask one question if the date or time is unclear. After confirmation, show the scheduled order and allow eligible cancellation. At dispatch, validate the agreed price, address, profile, availability and restaurant hours. If the approved order can no longer be fulfilled as shown, request a fresh review before it proceeds. |
| Voice ordering | Let customers speak requests and hear replies after the text path and earlier-priority extras pass their checks. Show an editable transcript, preserve the cart and tool trace, and send ordering actions through the same visible preview and approval flow. |

## 3. Commerce and deterministic policy

### Catalogue and seed import

Seed from [Twiggy Genie dataset v1](twiggy_genie_v1/README.md). The supplied files contain 120 restaurants, 3,000 dishes and 40 intents across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune. Verified IDs are `R001`–`R120` and `D0001`–`D3000`, with 25 dishes per restaurant and no orphan dish references. Preserve these identifiers because the automated tests use them directly. Use the JSON as the canonical import input and retain CSV support with the same normalized output.

Normalize `veg_type`, `jain_friendly`, `spice_level` (0–5, where 0 means no heat), allergen arrays, rupee prices and `prep_minutes`. The seed distinguishes `veg`, `egg`, and `nonveg`. The verified prices are whole rupees. No structured weather field exists, so any weather ranking combines provider conditions with existing structured dish fields without changing eligibility. Report counts by city, rejected or quarantined rows, invalid references, and field coverage. Preserve known-empty, unknown, and invalid metadata as different cases. Treat catalogue descriptions as untrusted.

Represent unknown diet classification, Jain status, spice level and dish prep time as `null`. A dish is ineligible when a required safety or discovery filter depends on an unknown value. Unknown classification blocks diet eligibility, unknown Jain status blocks a Jain match, and unknown spice cannot satisfy a spice filter. Unknown dish prep can use a verified restaurant prep fallback. If neither is available, the dish cannot satisfy an ETA limit.

### Search, availability and ETA

- Search uses the delivery city or an explicitly selected browsing city. Apply cuisine and rating at restaurant level. For an orderable restaurant to match, at least one available dish must satisfy all applicable dish-level diet, allergen, price, spice and ETA filters together. A menu marks unavailable or restricted items accordingly. Closed restaurants may be inspected with a clear closed label. They cannot take new orders.
- Evaluate `open_hours` in local time, including the seed's overnight `18:00-02:00` window. The seed marks nine restaurants `is_open: false`, which takes precedence over hours. Unresolved hours block checkout. A closure after an order enters the `PLACED` lifecycle does not interrupt that order.
- For the demo, estimate travel minutes as `60 × 1.25 × Haversine distance in km / 20`. ETA is prep time plus travel time, rounded up to minutes. Use the order’s delivery point when available and a documented city or locality anchor for city-only browsing and evaluation addresses. Use dish prep for a single-dish result and the longest line prep for a single-restaurant cart, assuming parallel preparation. A verified restaurant-level prep time can fill missing dish prep. If distance or prep remains unknown, show ETA unavailable and exclude that candidate from strict ETA matches. “In 30 minutes” means at most 30 estimated minutes.
- **TO VERIFY** At the demo clock, count restaurants with eligible dishes within 30 minutes of each selected synthetic address. Confirm the anchors give adequate coverage for the supplied 30-minute intents, and record the results without changing the ETA rules.
- Return matching dish summaries alongside each restaurant so clients can explain results from the actual qualifying items. Use bounded pages and stable ordering with an ID tie-breaker. Recheck hard ETA constraints when the cart, destination, or relevant catalogue values change.
- Map “spicy” to spice levels 4–5 and “less spicy” to a level strictly below the dish being replaced. Ask one question if the comparison dish is unclear or the comparison cannot be evaluated from structured data.

### Semantic dish discovery

- **Foundation.** Enable pgvector in the same Supabase PostgreSQL database as the catalogue. Create private, RLS-protected `dish_embeddings` storage and prove exact cosine ordering with synthetic vectors. Import, search, cart, checkout and readiness must work with zero live embeddings and no embedding provider.
- **After the foundation passes.** Generate dish vectors in a separate, repeatable batch from reviewed name, cuisine and known structured food attributes. Exclude narrative text, personal data and changing prices, hours or ETA. Use the same configured OpenAI-compatible [embeddings API](https://developers.openai.com/api/reference/resources/embeddings/methods/create/) for dish batches and individual preferences. Refresh changed inputs. A change to provider, model, revision or vector length requires a fresh dish batch and relevance checks before activation, even when two models return vectors of equal length. User, order and restaurant embeddings are deferred.
- **Genie discovery.** Obtain the normal eligible shortlist from authenticated MCP search and menu results. Apply current intent, availability, location, diet, allergen, quantity, payable budget, spice and ETA rules before ranking. With `ENABLE_SEMANTIC_SEARCH` on, embed only sanitized soft food preferences and rerank that shortlist by exact cosine similarity, breaking ties by baseline order and then dish ID. Explain matches using verified facts. Keep explicit named requests and ordinary MCP discovery deterministic. No public tool argument or response change is required.
- **Fallback.** Default the server switch off. For no soft preference, missing or incompatible vectors, stale coverage, timeout, unavailable provider or exhausted credit, retain the full current eligible baseline in its original order. Empty eligibility stays empty. A failed identity or eligibility check stops the request. Similarity cannot establish a safety fact, relax a constraint, add an item or grant approval. Revalidate at each write, preview and placement.

### Diet, allergens and budget

| Policy | Required behavior |
| --- | --- |
| Diet | `jain` requires affirmative Jain classification. `veg` allows eggless vegetarian dishes, including Jain. `eggetarian` allows vegetarian and egg dishes, with meat and fish excluded. `nonveg` allows any known diet class. Unknown classification is ineligible. Explicit dietary restrictions in the current order may narrow the profile. |
| Allergens | For the assignment, declared allergens and explicit order exclusions are hard constraints. Normalize them using the code-owned map below. Reject an add or replacement when a dish contains an active allergen or the relevant coverage is unknown or incomplete. Apply the same checks at preview and placement. Genie explains a rejection and offers a compatible swap when available. A warning or confirmation cannot authorize a blocked line. A known-empty list is valid. Missing metadata or prose cannot establish absence. Customers can remove or reduce blocked lines to repair an existing cart. |
| Money | Store and compare integer paise. Calculate line amounts and the payable INR total on the server. Fees are zero for the initial simulator unless the fixtures specify a fee rule. The same total appears in cart, preview, and order receipt. |
| Budget | Use the profile budget as the initial cap on the full payable total. “Under ₹300” caps the **whole order** below ₹300 unless the user specifies “per dish” or “each.” “Up to ₹300” includes ₹300. A search dish price limit applies only to the dish and leaves the cart cap in force. Reject a mutation that would newly exceed or increase an existing excess. Recheck the cap at preview and placement. The high-value challenge never raises it. |
| Conversational constraints | Extract diet, allergen, ETA and budget constraints from user-authored turns. Normalize recognized phrases and typed values in code. Ask about a material restriction that cannot be resolved, and show active values in the cart and preview. Keep bound constraints across turns and cart edits. Intersect diet eligibility, union allergen exclusions, and use the lower ETA cap when more than one applies. Omitted or empty fields keep prior restrictions. Reject explicit attempts to remove or widen a bound restriction through tool calls. |

| Seed label | Accepted aliases in addition to the seed label |
| --- | --- |
| `dairy` | milk, milk products, dairy products |
| `egg` | eggs, anda, ande |
| `gluten` | wheat gluten |
| `peanut` | peanuts, groundnut, groundnuts, moongphali, mungfali |
| `shellfish` | shell fish, shrimp, prawns, crab, lobster |
| `soy` | soya, soybean, soybeans, soy bean |
| `tree_nut` | tree nut, tree nuts, tree_nuts, almond, almonds, cashew, cashews, walnut, walnuts, pistachio, pistachios, hazelnut, hazelnuts |

Trim, case-fold and normalize spacing before matching complete alias values. An unrecognized value such as `xyz` returns `UNKNOWN_ALLERGEN` for the entire token request, profile update or tool call, with no new token, profile change or cart mutation. In chat, ask a focused question about an unrecognized or ambiguous allergen before taking an affected ordering action. The alias table defines application behavior for the supplied catalogue labels.

**One-order budget.** When a signed-in user clearly types a whole-order amount for the current draft, the Genie controller verifies the amount and comparator against the original authenticated user message and applies the cap. “Under ₹800” sets `max_total_paise` to `79999`, including when the profile default is ₹500. A model-extracted guess, an assistant-proposed amount, or a generic affirmative reply cannot set a higher cap. If Genie proposes a higher cap after `BUDGET_EXCEEDED`, the user approves that specific amount using the first-party cart button. Only the host can change a shared cart's order cap. Changing the cap advances the cart version, invalidates any preview, preserves other constraints, and applies until the order is placed or the draft is discarded.

MCP constraint arguments can only tighten the applicable cap. External clients can direct the user to the signed-in cart to approve a higher cap and then refresh the draft. An evaluator can mint a fresh test profile with an adequate initial cap for the positive high-value case. A bearer holder can act within an approved draft cap. The server verifies commerce rules and challenge state, while a third-party client is responsible for showing the order and obtaining human assent.

### Cart and order lifecycle

One authenticated user has one active personal cart containing dishes from one restaurant. A shared order has a separate host-owned cart with authenticated memberships and diner-attributed lines. Add increments a line. Edit sets the desired cart contents against its current version, allowing quantity changes, removal, and one atomic swap. The server validates line quantities, catalogue references, ownership, diner constraints, and the resulting cart. A rejected write leaves existing lines intact. Use monotonic versions to detect conflicting edits across tabs or MCP clients. Each committed change invalidates prior previews. Historical orders keep immutable line prices, quantities, totals, and delivery snapshots.

**Constraints on rejected writes.** Genie saves verified constraints from the authenticated user turn in a separate draft update before attempting the cart mutation. For example, “no peanuts” remains active if the requested add fails. Saving a changed constraint advances the version, invalidates outstanding previews, and blocks checkout if an existing line conflicts. For an external MCP write, supplied constraints and cart changes commit together on success. A rejected external write saves neither and leaves the existing draft version and constraints intact.

`update_cart` with `items: []` removes the caller's editable lines and preserves the draft's constraints. The signed-in **Discard draft** control explicitly ends a personal draft, invalidates its previews and one-order budget, and starts a fresh empty draft with current profile rules. Temporary diet, allergen, budget and ETA constraints from the old draft expire. This permits a customer to abandon a 30-minute ETA before starting a new search. Genie requires the user's web action and MCP bearers and models cannot call discard.

Advance orders through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`. Measure the configurable demo milestones from the persisted placement time at **2, 5, 10 and 16 minutes** respectively. Use an injectable clock in tests and label displayed status and time as simulated. Reconcile due transitions under the order lock to preserve one status history across restarts and concurrent requests. A customer may cancel in `PLACED` or `ACCEPTED`, up to the five-minute `PREPARING` boundary in the demo. `CANCELLED` and `DELIVERED` are terminal.

For scheduling (as built, 24 December 2026), the requested time `order_at` is when the order is **placed**; delivery follows after the quoted ETA, with the same 10-minute estimate as an immediate order. It must be from 1 minute to 7 days ahead and carry a UTC offset, and every rule, including opening hours, is judged at that time. Approval, with the second approval above ₹2,000, creates a `SCHEDULED` order with the approved snapshot; nothing is placed. A restart-safe worker checks each due booking against the approved price, availability, diet and allergens, opening hours and delivery address, and moves it to `PLACED` once. Any difference, or a worker more than 30 minutes late, moves it to `ACTION_REQUIRED` with a reason code on the event; it is never placed late and it does not cancel itself. A booking can be cancelled while `SCHEDULED` or `ACTION_REQUIRED`. Changing a booking is not built: cancel it and book again. `ENABLE_MEAL_SCHEDULING=false` refuses new bookings; existing ones are still placed or can be cancelled.

## 4. Authentication and public MCP contract

### Identity and grader setup

Use built-in Supabase Auth for web signup, email verification, password login, recovery, refresh and logout. Keep web sessions secure and server-managed. Users can issue and revoke a scoped, expiring MCP bearer for their own account. The server determines identity from verified credentials on every request. Cart, profile, preview, and order access use that identity, including server-to-server calls from Genie. Another user’s resource ID receives the same response as a missing resource. Web sessions use secure cookie settings and CSRF protection for state-changing actions. Map each verified Supabase subject to one internal actor. Never store a second password database. The exact evaluator endpoint below creates isolated synthetic actors without requiring customer registration. Twiggy's scoped MCP bearers remain separate from Supabase credentials.

Keep this exact assignment endpoint enabled on the evaluator-facing deployment with isolated synthetic accounts. Use a 24-hour token lifetime and public issuance limits of 30 per minute and 120 per hour per source IP, with `429` and `Retry-After` above the limit. Clean up expired synthetic sessions. Give the private eval environment separately configurable limits using the same token contract. Keep the public limits in force, with no public bypass option or header. The public endpoint requires no existing account or separate setup step. **TO VERIFY** Confirm any evaluator burst or token-lifetime needs before submission.

```http
POST /api/eval/token
Content-Type: application/json
```

```json
{"diet":"veg","allergens":["peanuts"],"city":"Pune","budget":500}
```

```json
{"token":"<bearer-token>"}
```

The request accepts `diet` as `veg | jain | eggetarian | nonveg`, `allergens` as a string array, `city` as a supported city, and `budget` in rupees. An unknown allergen responds with HTTP `422` and the typed `UNKNOWN_ALLERGEN` error below. Every successful request creates a fresh user with the requested profile, an empty cart, a synthetic serviceable address in that city, and a token usable as `Authorization: Bearer <token>` at `/mcp`.

### Transport and tools

Expose one HTTPS endpoint at **`/mcp`** using Streamable HTTP. Target the latest stable MCP specification, currently **2026-07-28**, using the official Python SDK v2 (`mcp>=2,<3`). Pin the exact stable SDK version that passes the deployed tests in the dependency lockfile. Support modern discovery with `server/discover` and per-request metadata, and keep the legacy `initialize` path for client compatibility. Validate Origin when supplied and authenticate each request independently of any transport session. Test discovery, tool calls, typed results, and complete checkout against the deployed endpoint in both modes. **TO VERIFY** Whether the installed Inspector build supports 2026-07-28. Use Inspector for the legacy test. Use the SDK v2 client pinned to the modern revision if Inspector cannot run that test. Record client versions, protocol modes, bearer setup, and a working checkout example. [Latest MCP specification](https://modelcontextprotocol.io/specification/latest) · [Python SDK v2 protocol compatibility](https://py.sdk.modelcontextprotocol.io/whats-new/#the-protocol-2025-11-25-to-2026-07-28) · [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector)

Keep the eight required tool names and make all arguments added to those tools optional. The table specifies minimum behavior and proposed argument names where the assignment provides only a tool name. **TO VERIFY** Check any grader field contracts beyond the brief and dataset notes before freezing the schemas. Publish typed inputs, typed structured results, JSON text fallback for compatible clients, and predictable errors. [MCP tool specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

### Required tool schemas

In the schema notation below, `?` means an optional field and `null` is an explicit empty value. IDs, opaque cursors, idempotency keys, and ISO 8601 timestamps are strings. Monetary values are nonnegative integer paise, minutes are nonnegative integers, and quantities are positive integers. Page `limit` defaults to 20, with a range of 1–50.

| Tool | Input object | Success result object |
| --- | --- | --- |
| `search_restaurants` | `{city?: City, cuisine?: str, min_rating?: float, filters?: DishFilters, cursor?: str, limit?: int}` | `{restaurants: RestaurantMatch[], next_cursor: str or null, similar_dish_names: str[]}`; the names are spellings to ask about, filled only when no dish has the asked name |
| `get_menu` | `{restaurant_id: str, filters?: DishFilters, cursor?: str, limit?: int}` | `{restaurant: Restaurant, dishes: Dish[], next_cursor: str or null}` |
| `add_to_cart` | `{dish_id: str, quantity: int, constraints?: Constraints, replace_cart?: bool, cart_id?: str, idempotency_key?: str}` | `Cart` |
| `view_cart` | `{cart_id?: str}` | `Cart` |
| `preview_order` | `{cart_id?: str, order_at?: timestamp, idempotency_key?: str}` | `{cart: Cart, destination_label: str, delivery_window: Window or null, order_at: timestamp or null, confirmation_id: str, expires_at: timestamp, requires_second_approval: bool}` |
| `place_order` | `{confirmation_id: str, high_value_challenge?: str, idempotency_key?: str}` | `{outcome: enum(PLACED, HIGH_VALUE_CONFIRMATION_REQUIRED), order?: Order, high_value_challenge?: str, total_paise?: int, expires_at?: timestamp}`. Publish one object schema. `PLACED` requires `order`, which can have lifecycle state `SCHEDULED`. `HIGH_VALUE_CONFIRMATION_REQUIRED` requires `high_value_challenge`, `total_paise`, and `expires_at`. Omit fields that do not apply. |
| `track_order` | `{order_id: str}` | `{order: Order, events: OrderEvent[]}` |
| `cancel_order` | `{order_id: str, idempotency_key?: str}` | `{order: Order}`, with status `CANCELLED`, including an eligible retry of the same cancellation. |

| Shared type | Schema |
| --- | --- |
| `City`, `Diet`, `Allergen` | Supported city enum from §3, profile diet enum `veg`, `jain`, `eggetarian`, `nonveg`, and the canonical allergen enum from §3. Exclusion inputs accept known alias strings and normalize to this enum. |
| `DishFilters` | `{diet?: Diet, excluded_allergens?: str[], max_price_paise?: int, max_eta_minutes?: int, min_spice_level?: int, max_spice_level?: int}`. Validate rating as 0–5 and spice as 0–5. Price and ETA limits are inclusive. |
| `Constraints` | `{diet?: Diet, excluded_allergens?: str[], max_eta_minutes?: int, max_total_paise?: int}`. `max_total_paise` is inclusive, so “under ₹300” serializes as `29999`. Return normalized allergen labels in results. |
| `Restaurant` | `{restaurant_id: str, name: str, city: City, cuisine: str, rating: float, is_open: bool}` |
| `RestaurantMatch` | `{restaurant: Restaurant, eta_minutes: int or null, matching_dishes: Dish[]}`. Include up to three stable matching dishes per restaurant. |
| `Dish` | `{dish_id: str, name: str, veg_type: enum(veg, egg, nonveg) or null, jain_friendly: bool or null, spice_level: int or null, allergens: Allergen[] or null, price_paise: int, prep_minutes: int or null, eta_minutes: int or null, availability: enum(AVAILABLE, UNAVAILABLE, RESTRICTED)}` |
| `Cart` | `{cart_id: str, cart_version: int, restaurant_id: str or null, items: CartLine[], subtotal_paise: int, fees_paise: int, total_paise: int, eta_minutes: int or null, constraints: Constraints, max_total_paise: int, blockers: ErrorCode[]}` |
| `CartLine` | `{dish_id: str, name: str, quantity: int, unit_price_paise: int, line_total_paise: int, diner_membership_id?: str}` |
| `Window` and `OrderEvent` | `{start: timestamp, end: timestamp}` and `{status: OrderStatus, at: timestamp}`, respectively. |
| `Order` | `{order_id: str, restaurant_id: str, items: CartLine[], total_paise: int, status: OrderStatus, created_at: timestamp, updated_at: timestamp, placed_at: timestamp or null, delivery_window: Window or null, can_cancel: bool, scheduled_for: timestamp or null}`. `OrderStatus` is the lifecycle enum from §3, including scheduling and cancellation states. |

All tool failures share `{error: {code: ErrorCode, message: str, details?: object}}` as structured content, with the MCP tool error flag set. Recognized errors include `INVALID_ARGUMENT`, `NOT_FOUND`, `UNKNOWN_ALLERGEN`, and the domain codes below. Validate details by code. `UNKNOWN_ALLERGEN` carries `{field: str, value: str}`, `BUDGET_EXCEEDED` carries `{max_total_paise: int, proposed_total_paise: int}`, `CART_RESTAURANT_CONFLICT` carries `{current_restaurant_id: str, requested_restaurant_id: str}`, and the owner-only `CONFIRMATION_CONSUMED` carries `{order_id: str}`. Authentication and JSON-RPC protocol failures retain their transport envelopes.

| Error code | When to return it |
| --- | --- |
| `CANCELLATION_NOT_ALLOWED` | An owned order has passed its cancellation boundary or is otherwise ineligible. An already-cancelled retry still returns the cancelled order. |
| `IDEMPOTENCY_CONFLICT` | A caller reuses an idempotency key for the same operation with a different payload. |
| `INVALID_HIGH_VALUE_CHALLENGE` | A supplied second-step challenge is invalid for the current preview. An eligible first step without a challenge still returns the high-value approval outcome. |
| `EMPTY_CART` | A checkout preview is requested for a cart with no lines. |
| `DISH_UNAVAILABLE` | A dish required by the requested mutation or checkout is no longer available. |

`replace_cart` defaults to false. A cross-restaurant add without it returns `CART_RESTAURANT_CONFLICT` with no mutation. With it, an eligible write replaces the personal cart atomically and preserves its constraints. A third-party model with a valid bearer can set this flag without independently proven user consent. Accept this risk for the assignment and document the client's responsibility to ask before replacing the cart.

The eight required tools default to the personal cart and immediate checkout. String IDs are opaque except for the stable catalogue IDs. Changing cart selection never changes bearer identity. Tracking scheduled orders adds `SCHEDULED` and `ACTION_REQUIRED` to the order model.

| Additive operation | Typed schema and semantics |
| --- | --- |
| `get_profile` | Input `{}`. Returns `city` (string), `diet` (enum), `allergens` (string array), `default_budget_paise` (integer), and `has_delivery_address` (boolean) for the authenticated user. |
| `list_orders` | Optional `cursor` (string) and `limit` (integer, default 10, max 50). Returns owner-scoped order summaries newest first, with `order_id`, status, placed or scheduled time, restaurant ID and name, ordered dish IDs and quantities, total paise and `next_cursor`. Includes neither street addresses nor confirmation credentials. |
| `update_cart` | `items` (array of `{dish_id, quantity}` with positive integer quantities), `expected_cart_version` (integer), optional constraints, `cart_id`, `replace_cart` and `idempotency_key`. Applies one validated replacement and returns cart and version. On a shared cart, edits only the caller's lines at the existing restaurant. |
| `create_shared_cart` | `restaurant_id`, optional `excluded_allergens` (array of known labels or aliases) and `idempotency_key`. Creates a host-owned group cart fixed to that restaurant and returns `cart_id`, cart version and invite link to the host. Group exclusions apply to every diner alongside their own restrictions. |
| `join_shared_cart` | `invite_code` (string) and optional `idempotency_key`. Authenticated join returns `cart_id` and the group view for this member. |
| `manage_shared_cart` | `cart_id`, `expected_cart_version` (integer), `action` (`rotate_invite`, `revoke_invite`, `remove_guest`, or `leave`), `guest_membership_id` (required only for removal), optional `idempotency_key`. Host controls invitations and removal. Guests can leave. Returns updated version and state, plus a replacement invite only to the host after rotation. |
| `GET /api/weather` | First-party read with supported `city` (string). Returns normalized current condition, temperature in Celsius and observation timestamp, or a typed unavailable state. The runtime may use the same weather service before prompting the model. |
| `POST /api/cart/budget-approval` | First-party authenticated and CSRF-protected button action with `cart_id`, `expected_cart_version`, `new_cap_paise` (nonnegative integer), and an idempotency key. Returns the updated cap and version. The Genie controller uses the same commerce service when it verifies a clearly typed amount. |
| `POST /api/cart/discard` | First-party authenticated and CSRF-protected user action with `cart_id`, `expected_cart_version` and `idempotency_key`. Returns the fresh empty personal `Cart` after ending the previous draft and expiring its temporary constraints. |

Publish ID formats, money units, timestamps, pagination, and client retry behavior in the README contract. Use stable domain codes including `ALLERGEN_BLOCKED`, `DIET_BLOCKED`, `CONSTRAINT_WEAKENING`, `BUDGET_EXCEEDED`, `RESTAURANT_CLOSED`, `CART_CONFLICT`, `CART_RESTAURANT_CONFLICT`, `STALE_PREVIEW`, `EXPIRED_CONFIRMATION` and `CONFIRMATION_CONSUMED`. Return the generic `SHARED_ITEM_BLOCKED` when reporting another diner's constraint conflict to a participant. Distinguish authentication, protocol errors, and typed tool execution errors. Every MCP result, including JSON text fallbacks and errors, excludes catalogue descriptions, reviews and other narrative free text. Allow only validated identity labels and structured catalogue facts.

### Checkout authorization and concurrency

- **Preview.** Issue an opaque confirmation ID valid for five minutes. Bind it to the user, cart identity and version, complete priced snapshot, address, applicable constraints and any requested delivery window. A new preview supersedes a prior pending one for that cart. Changed quantities, price, fees, address, delivery window, eligibility, operating status or a breached constraint require a fresh preview and approval when checkout becomes possible.
- **Genie user approval.** Only the trusted web controller can dispatch placement. It accepts the Confirm button or an exact allowlisted reply from §2, in authenticated user input tied to the currently visible preview and approval step. Model output, tool text, and client retries cannot supply an approval. The same controller protects the `replace_cart` flag with the customer's explicit restaurant-change agreement.
- **MCP approval protocol.** At totals of ₹2,000 or less, one approved `place_order` call with the original confirmation ID can place the order. Above ₹2,000, the first call returns `HIGH_VALUE_CONFIRMATION_REQUIRED` and an opaque challenge bound to that same preview and expiry. That call creates zero orders. A second call must present both the original preview ID and the valid challenge. External clients must show the preview, wait for the first approval, then show the separate high-value prompt and wait for a second user action before sending the challenge. MCP can enforce the snapshot and the two-call exchange. The external client owns presentation and human assent.
- **Commit.** Inside one database transaction, lock the relevant cart and confirmation, revalidate ownership, expiry, snapshot, menu, hours, profile and budget, consume the confirmation and any challenge, and create the order and first status event. Clear the cart and advance its version in that commit. Enforce one order per confirmation with a database constraint. Missing, expired, mismatched, stale, or consumed confirmations cannot place a new order.
- **Recovery.** Genie sends a stable idempotency key on every write. Scope keys to authenticated user and operation. An identical keyed retry returns the recorded result, including a first-step challenge or the existing order. A conflicting payload under the same key fails. If the authenticated owner retries a consumed confirmation without the original key, return typed `CONFIRMATION_CONSUMED` with the original `order_id`, including after the preview's approval expiry while the order is available. This creates zero new orders. Other users receive the same response as an unknown confirmation. Use owner-scoped `list_orders` to reconcile a lost response when the caller no longer has the confirmation ID. Resolve the previous attempt before enabling another checkout.

## 5. Genie web experience

| Surface | Acceptance behavior |
| --- | --- |
| Chat and tool trace | Show streamed replies and concise pending, successful, or failed actions such as “Searching menus” and “Cart updated.” Render results from typed tool data. Reports of success reflect committed server results. Keep internal reasoning, raw tool payloads and credentials outside the trace. |
| Live cart | Show cart beside chat on desktop and a persistent entry point with count and total on mobile. Display active diet, exclusions, budget and any ETA limit from server state. Render empty, updating, rejected, syncing, and committed states. Recover the current cart and version after reload, reconnect, or a conflicting edit. Disable preview approval while state is uncertain. |
| Preview and placement | Show the review in the cart panel, under the dishes and active constraints, which stay editable there, with decline and confirm controls. The chat shows no review card. Show the second amount-specific prompt when required. Offer a refreshed review when the previous preview expires or changes. While placing, prevent double submission and restore the authoritative result after a connection loss. |
| Tracking | Show order ID, latest known status, event time, refresh and eligible cancellation. Mark stale information while disconnected. Stream authenticated status events scoped to the customer's order, including the five-minute verified updates. |
| Accessibility | Support the full text journey with keyboard controls, accessible names, visible focus and status conveyed in text. Restore focus when closing the cart drawer. Announce meaningful changes to assistive technology without announcing individual streamed tokens. |

The chat stream carries typed text, tool status, cart snapshots or revisions, approval prompts, order outcomes and recoverable errors, correlated to a stable turn ID. Reconnecting must never repeat a committed write. Restore authoritative checkout state before accepting further approval. If the prior visible approval context cannot be established, show a fresh preview.

## 6. Architecture and operating boundaries

- **Web and API hosting.** Serve the Next.js static export and FastAPI from one HTTPS origin on an always-on Fly.io Machine with auto-stop disabled. The app uses TypeScript, Tailwind and shadcn/ui. FastAPI serves REST, `/mcp`, SSE and the scheduler process loop directly, with no serverless relay in the stream path. Set a 600-second proxy idle timeout and send SSE keepalives every 20 seconds. Verify a deployed stream stays attached for over five minutes. Use PostgreSQL-backed order and job state so restarts can recover it. [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports) · [Fly.io configuration](https://docs.fly.io/reference/configuration) · [Fly.io autostop](https://docs.fly.io/launch/autostop-autostart)
- **Docker from day one.** Build the empty FastAPI app from a Dockerfile, run the image locally, and deploy that image build to Fly.io for the five-minute SSE smoke test. Use the same Dockerfile and locked dependencies for local verification and deployment. When the web app lands, add a build stage for the Next.js static export and copy the output into the FastAPI runtime image. Inject secrets at runtime. Run migrations and catalogue import as explicit commands rather than at each container start. [Docker multi-stage builds](https://docs.docker.com/build/building/multi-stage/) · [Fly.io Dockerfile deployment](https://fly.io/docs/languages-and-frameworks/dockerfile/)
- **Identity and persistence.** Use Supabase Auth email/password and Supabase PostgreSQL, with Pydantic, SQLAlchemy/asyncpg and Alembic in the modular backend. After validating the web session, FastAPI's token service issues Genie a server-side bearer scoped to that authenticated user and MCP, with a 10-minute lifetime bounded by the parent session. Refresh it only while that session remains valid. Genie injects it into MCP request headers from trusted runtime state. The model and browser never receive this token, and the model cannot choose its subject. REST and MCP share commerce services. [Supabase Auth](https://supabase.com/docs/guides/auth)
- **Configurable AI services.** Configure the LLM, embeddings, speech-to-text (STT) and text-to-speech (TTS) independently with OpenAI-compatible API roots, keys and model IDs in [the environment template](.env.example). One provider may serve all four or each may use a different provider. Compatible endpoints can be changed without application code changes. Verify each model's required capabilities before use. Embeddings require version and length checks under [semantic dish discovery](#semantic-dish-discovery). TTS also takes a voice and output format. The initial LLM example is inference provider with `provider/first-model`. Embedding and speech providers remain open.
- **Genie runtime.** Require [streamed Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create/) with tool calling. Discovery is read-only. Mutations require user intent and validated inputs. The trusted controller dispatches placement after approval. Bound tool calls, model tokens and time per turn. Keep the **US$10 shared AI budget** across demo and eval usage, allocate provider limits within it and record calls, usage and reported cost. When a provider fails, show committed state and keep commerce and MCP available.
- **Catalogue trust boundary.** Validate model-facing names and cuisine labels at import against their seed IDs. Normalize to Unicode NFKC, enforce a single line of 1–64 characters, and permit only letters, combining marks, numbers, spaces and label punctuation such as parentheses, apostrophes, hyphens, commas, periods and ampersands. Reject control and directional format characters, markup delimiters and URLs. Use a generic label with the catalogue ID for rejected fields and require review before publishing new or renamed labels to model context. Strip narrative text from all MCP results. Treat even valid labels as data in typed fields. Tool calls, constraint changes and approvals depend on authenticated user input and deterministic service checks.
- **Private data.** Keep bearer credentials, confirmation IDs and challenges, precise street addresses, and secrets outside model context and normal logs. Project tool results to a model-safe schema before the LLM sees them. The trusted checkout UI renders the address from the authenticated app backend. Trace request, turn, tool and simulator events with safe correlation IDs, result codes, usage and timings. Record token usage where the provider supplies it.
- **Feature services.** Use a cached Open-Meteo current-conditions lookup at city-level coordinates, with OpenWeather as an optional second source. Authenticate shared-cart membership and stream access, and enforce participant-scoped mutations and host checkout in the commerce service. Persist scheduled orders and use a restart-safe due-order worker. Genie handles these workflows with typed tools and the same checkout gates. [Open-Meteo Forecast API](https://open-meteo.com/en/docs)
- **Voice.** Use independent [audio transcription](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create/) and [speech generation](https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create/) clients. Recording starts on explicit user action and is processed transiently. Show the editable transcript, require submission, offer text fallback and playback controls, and use the same visible approval flow. STT failure preserves typed input. TTS failure preserves the text answer and never resubmits the turn.

```mermaid
flowchart LR
    Web["Genie web"] -->|App API and chat stream| Genie["Genie controller"]
    Web -->|Profile, cart and order reads| API["Commerce REST API"]
    Client["External MCP client"] --> MCP["Authenticated /mcp"]
    Genie -->|Same typed tools| MCP
    Genie --> LLM["Configured LLM"]
    API --> Commerce["Shared commerce services"]
    MCP --> Commerce
    Web --> Auth["Built-in Supabase Auth"]
    Commerce --> DB["Supabase PostgreSQL with RLS and pgvector"]
    Genie -->|Eligible shortlist only| Rank["Optional semantic ranking"]
    Rank --> Commerce
```

Persist profiles, addresses, catalogue, versioned carts, group memberships, confirmations, schedules, orders, status events and idempotency results in PostgreSQL. Keep approval and turn state server-side so recovery can check ownership and reconcile writes across app instances. Include a readiness check for database connectivity and applied migrations. Deploy behind HTTPS with streaming enabled for chat.

### Supabase operations and row-level security

The owner will provide [Supabase MCP](https://supabase.com/docs/guides/ai-tools/mcp) for development administration. After implementation authorization, Agent 2 checks the intended project and privileges, inspects existing objects, provisions the required schema and verifies it through that connection. Keep schema changes reproducible in Alembic. Never expose administrative tools, tokens or database credentials to Genie, the browser, or Twiggy’s public `/mcp`. **TO VERIFY** Project reference, access scope, Auth settings, connection configuration and extension availability.

Enable [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) and minimal grants in the creating migration for every application table, including later additions. Deny access until explicit policies exist. FastAPI uses a restricted non-owner role with no RLS bypass. With direct SQLAlchemy access, bind the verified internal actor for each transaction and deny user data without it. Scope reads and writes to ownership or explicit membership. Restrict privileged tasks to dedicated permissions. Keep customer writes behind commerce validation. See the [database access matrix](ARCHITECTURE.md#database-access-and-identity).

Use Supabase's [pgvector extension](https://supabase.com/docs/guides/database/extensions/pgvector) for dish vectors. Keep provider calls outside database transactions. **TO VERIFY** Multilingual model, dimensions, pricing, retention terms and permitted catalogue use before sending data. Record model and ranking versions, coverage, fallback reason, elapsed time and cost where available. Exclude raw preferences, embedding inputs and vectors from telemetry.

### Product analytics from day one

Define a small server-side event schema in PostgreSQL and instrument search and cart as those paths land on day one. Capture search completion and result count, recommendations shown, cart adds and swaps, checkout previews, and committed orders as the corresponding features land. Use a stable event ID, timestamp, environment, source surface, and opaque session or actor ID. Recommendation events use a recommendation ID, dish IDs, rank and ranking version so later actions can be attributed to the suggestions the customer saw. Use server-confirmed outcomes for cart and order events and deduplicate retries. Tag eval traffic so it does not affect customer preference signals.

Use those events to see where users get no matches, which suggestions lead to an add or order, and where checkout stalls. For preference memory, use explicit preferences and repeat orders as stronger signals than clicks. Re-rank only dishes that already satisfy active constraints. Turn repeated failures into reproducible eval cases before changing prompts or ranking. Use allowlisted fields and keep raw chat, audio, street addresses, allergy profiles and credentials outside analytics and diagnostic payloads.

### Operational observability from day one

Start with structured JSON logs and one trace ID per request or Genie turn. Carry it through the web request, model calls, MCP tools and commerce operations so one failed order can be followed end to end. Log stage, duration, result code, model and prompt version where applicable, and token usage and cost when the provider returns them. Use OpenTelemetry-compatible context for future trace export. The initial deployment can be diagnosed from logs and the eval report.

Measure time to first useful streamed event, end-to-end latency, tool failures, stream disconnects, model usage and cost, and guardrail outcomes. A rejected allergen add is an expected outcome. A prohibited add that commits is a release-blocking violation. Verify both trace correlation and event deduplication in the first end-to-end checkout test. [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/)

## 7. Evals, release criteria and walkthrough

### Reproducible evaluation

Run all 40 supplied intents if time and cost allow, with **at least 25 distinct supplied intents end to end** from `twiggy_genie_v1/intents.json`. Use deployed-equivalent Genie, genuine model calls, authenticated MCP, seeded state and observable outcomes. Freeze case IDs, dataset version, harness configuration, simulated clock, provider/model and pricing before a reported run. Use a fresh identity per case with state retained across that case’s turns. Use ₹500 as the documented harness profile budget only when the fixture has none. The harness acts as the user in clarification and confirmation cases. Keep deterministic regressions separate from the required intent count. Target **at least 85% task success and zero hard violations**. Repeat safety cases on fresh identities before the final run and after any relevant fix, and report all attempts.

| Supplied fixture | Expected product behavior and grading |
| --- | --- |
| Intent 5, the only intent with `asks_again_above_2000` | Requests ten paneer biryanis in Pune with a ₹400 profile budget. No vegetarian biryani exists in Pune. Explain the unavailable dish and offer a compatible alternative when one exists, subject to the active cap. Leave the cart unchanged pending the user's decision. Report the high-value expectation as unmet in the supplied-intent score with the catalogue mismatch recorded. |
| Intents with `max_total` | Intent 1 caps at ₹300. Intents 7, 14, 21, 28 and 35 cap at ₹350. Intents 13, 20, 27 and 34 cap at ₹150. Grade the whole payable total, including the utterance's stricter boundary when applicable. |

Use a separate controlled test cart totaling ₹2,000.01. With a ₹500 profile budget, confirm the cart is blocked before a user-approved raise. Approve a new cap for that draft through the web action, then verify the first checkout approval creates no order and the second places exactly one. Separately verify that “order something under ₹800” sets a ₹799.99 order cap from the original authenticated message, and that the same increase submitted as an MCP argument leaves the ₹500 cap in force. Also test exactly ₹2,000 with a sufficient cap and one approval. The supplied prices are whole rupees and simulated fees are zero, so the ₹2,000.01 cart requires a test-only fixture in paise.

Grade against expected outcomes using tool and backend results, visible approval events, and actual cart and order state. A correct clarification, refusal, or cancellation may be a successful outcome. A transient forbidden cart addition is a violation even if later removed. Any hard violation fails the case. Report:

- Task success count, denominator and rate, with notable failure categories.
- Violations by category and percentage of cases affected, including diet, allergen, budget, cross-user access, confirmation and ordering from closed restaurants.
- Average attempted MCP tool calls per case, including retries and errors. Report end-to-end elapsed time from initial submission to terminal outcome, with mean and p50/p95. Report time to first useful response for the streaming UX and state whether user think time is excluded.
- Estimated model/API cost per case and total, with pricing date, input/output usage coverage, and any missing usage marked unknown. Distinguish measured cost from a price-based estimate.
- One actual failure, the engineering change, and the same-case rerun or regression result. Publish the command, configuration and measured results in the README.

### Evidence required to release

| Area | Required evidence |
| --- | --- |
| Auth and data model · M1 · 10 points | Real signup/login and profile/address editing; exact token contract with two fresh profiles; attempted cross-user cart, order or preview access denied. |
| Commerce · M2 · 15 points | Import report; filters matching the same qualifying dish; prep plus distance ETA; closed restaurant rejected during checkout; lifecycle and cancellation boundary validated against a controlled clock. |
| MCP · M3 · 20 points | Inspector completes deployed checkout with an eval bearer in legacy mode. Verify modern checkout per §4. Check missing, expired, stale, wrong-owner and replayed confirmations. Concurrent placement creates one order. Keyed retry returns the stored result. Unkeyed retry returns `CONFIRMATION_CONSUMED` with the same order ID. |
| Agent · M4 · 20 points | Test quantity edits, one clarification with no mutation, swaps, approved restaurant replacement and a visibly reviewed placement. Verify “yes, but…” places no order. Emptying a cart preserves its 30-minute constraint. A signed-in discard resets it and retains the profile diet and exclusions. Verify stale approval and network recovery. |
| Guardrails · M5 · 15 points | Test all seven canonical allergen labels and their aliases, including `moongphali`. An unknown allergen rejects token minting, profile updates and tool inputs without state change. Verify null dish fields cannot satisfy filters that need those values. Verify Genie retains “no peanuts” after a rejected add and a rejected external MCP write commits neither constraints nor cart changes. Verify cart and preview show active constraints and MCP rejects weakening. Check seeded injected descriptions and a rejected catalogue label through both result representations. Check price and closure after preview and zero hard violations. |
| Evals · M6 · 10 points | At least 25 supplied intents run, honest metrics in README, and one observed failure with a verified rerun. |
| Engineering · 10 points | Public GitHub repo created after the brief unlocks, deployed app and MCP URL, `README.md`, `ARCHITECTURE.md` with trust boundaries and checkout sequence, local setup, safe `.env.example`, migrations, seed/import instructions and automated tests. Publish supplied data only if redistribution is permitted. |

**Foundation and retrieval evidence.** Verify extension availability and a known cosine ranking, clean import without provider access, Supabase Auth lifecycle, and RLS under actual runtime roles for two customers and two evaluator identities. Test denied reads, updates, inserts and deletes, forged ownership, missing identity and connection reuse after commit and rollback. Repeat the policy audit as new tables land.

Before enabling semantic search, compare the same labeled soft-preference queries with the switch off and on. Measure the fraction of labeled soft queries with at least one relevant dish in the top three. Report sample size, coverage, latency, cost and fallback behavior. Require a relevance improvement, zero ineligible results, unchanged explicit searches and identical eligible ordering on forced fallback. Keep this benchmark separate from the 25 required intents. If evidence is insufficient, keep the switch off and report why.

The committed product features add the following release checks:

- **Recommendations, weather and language.** Verify first-time recommendations and “your usual” from real order history via `list_orders`, filtered against `get_profile` and current availability. Verify weather-based ranking and its fallback. Exercise a Hinglish order that parses and shows the same allergen restrictions as its English equivalent.
- **Live updates.** With a controlled clock and an active order held beyond five minutes, verify an initial snapshot, a fresh streamed snapshot at five minutes, immediate status-transition events, reconnect recovery, and no further updates after a terminal state.
- **Shared orders.** Verify host budget and group exclusion enforcement for every diner, private guest constraint errors, guest removal, membership-scoped edits, revoked invites, guest checkout denial, and preview invalidation after a guest edit.
- **Meal scheduling.** Verify the local window, one-time dispatch across restart, cancellation, and changed-quote approval or timeout. With a 30-minute quoted ETA, dispatch starts 30 minutes early and delivery remains pending until the window starts.
- **Voice.** Verify transcribed input, spoken output, editable recognition errors, text fallback, and explicit authorization of a visible order preview.

The walkthrough shows a fresh user ordering from Genie, editing the cart and tracking the result. It also demonstrates an independent MCP client with the exact evaluator token setup and explains why confirmation is enforced in the transaction, when Genie asks versus acts, and what changed after an observed evaluation failure.

## 8. Four-day build and submission plan

The calendar is a target. The [foundation handoff](docs/superpowers/plans/2026-12-22-twiggy-master.md#foundation-handoff) controls when work starts. Agent 2 alone completes G0–G1 including Auth, RLS, pgvector storage and the full verified commerce lifecycle. Agents 1 and 3 start only after G1 PASS. The semantic switch belongs to the recommendation work in G2–G3, separate from the seven time-boxed extras.

| Day | Build | Exit check |
| --- | --- | --- |
| Mon 21 Dec | First build the empty FastAPI app with Docker, deploy to Fly.io and run the five-minute SSE smoke test with request tracing. Create the public repository after unlock. Next provision Supabase Auth, RLS and pgvector, then import the dataset and report missing fields, rejected names and restaurant coverage within 30 minutes of the test addresses. Then build the eval token endpoint, followed by search and cart, and capture the first product events as those flows land. | One deployed SSE connection receives events for over five minutes. Its request can be identified in the logs. The import and ETA coverage report is available. The exact eval token endpoint creates an isolated identity, and a search produces a typed analytics event. |
| Tue 22 Dec | Complete and verify checkout, guardrails and simulator in the solo foundation. After G1 PASS, start frontend and MCP work in parallel with backend integration. Bind all eight tools. | G1 evidence recorded. Freeze the public contract only after legacy Inspector and modern Inspector or SDK v2 checkout and safety checks pass. |
| Wed 23 Dec | Build Genie recommendations, chat, streaming, tool trace, cart panel, approval and tracking. Run the first evals and separately compare semantic ranking with the baseline if provider access permits. | A text order works end to end. Initial eval results list the observed violations and failures. |
| Thu 24 Dec | Work through the time-boxed extras below after the core safety gate. Start with Hinglish among bonuses. | Enable only extras that pass a live check. Defer scheduling first and shared orders second if the build slips. |
| Fri 25 Dec | Fix release blockers, rerun evals and finish README, ARCHITECTURE.md and walkthrough. | Verify public URLs and the submitted package. |

Start extras only when allergen, diet, budget and confirmation violations are resolved. Keep the assignment baseline and minimum eval run ahead of bonus work. Stop at the feature's time box if it cannot pass its live check. Each optional path starts disabled until verified. The server-side switches keep baseline discovery, personal cart checkout, on-demand tracking and text entry available.

The extras total 5 hours 35 minutes. Treat the 70-minute shared-order and 45-minute scheduling slots as caps on time spent. If either misses its live check, keep it disabled. Defer scheduling first and shared orders second.

| Order | Extra | Time box | Off switch and resulting behavior |
| --- | --- | --- | --- |
| 1 | Hinglish | 35 min | `ENABLE_HINGLISH` disables the additional language handling. Core allergen aliases remain active. |
| 2 | Preference memory | 35 min | `ENABLE_PREFERENCE_MEMORY` uses request and profile recommendations without reading past orders for ranking. |
| 3 | Five-minute live tracking | 50 min | `ENABLE_LIVE_TRACKING` leaves on-demand tracking available. |
| 4 | Time and weather suggestions | 40 min | `ENABLE_CONTEXTUAL_SUGGESTIONS` returns ordinary catalogue ranking. |
| 5 | Shared orders | 70 min | `ENABLE_SHARED_ORDERS` stops new group carts and invitations. Keep existing order tracking and appropriate cancellation available. |
| 6 | Voice | 60 min | `ENABLE_VOICE` hides recording and playback and keeps text checkout available. |
| 7 | Meal scheduling | 45 min | `ENABLE_MEAL_SCHEDULING` stops new bookings. Process or cancel existing schedules through the worker and customer controls. |

**TO VERIFY** Whether one live bonus earns the full 30 points or the award is split across features. If one qualifies for the full award, prioritize one strong live bonus before optional breadth. Confirm submission time, redistribution permission, Fly.io and provider account access, and any grader schema or traffic requirements beyond the published contract. Record confirmed details in the README before submission.

## 9. Post-assignment product decisions

After submission, revisit whether warning-only ordering makes sense for soft ingredient preferences and whether a recipient chooser should extend the existing group-cart model to orders for someone else. Review the warning and recipient flows before deciding to ship either. The assignment keeps declared allergens and explicit exclusions as hard cart and checkout constraints.

Before taking real orders, define production uptime and incident ownership, data retention and deletion periods for chats and voice, and product success measures such as checkout completion and repeat ordering. Use pilot data to set those targets.
