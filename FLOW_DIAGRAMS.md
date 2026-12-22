# Twiggy Genie flow diagrams

These diagrams show the proposed interactions across the [system architecture](ARCHITECTURE.md). The [PRD](prd.md) defines the full tool contract, policies, and build priorities.

## Core flows

- [Supabase foundation](#supabase-foundation)
- [Identity and external MCP ordering](#identity-and-external-mcp-ordering)
- [Row-level access](#row-level-access)
- [Genie chat and tool dispatch](#genie-chat-and-tool-dispatch)
- [Catalogue search and cart writes](#catalogue-search-and-cart-writes)
- [Checkout and recovery](#checkout-and-recovery)
- [Order tracking and cancellation](#order-tracking-and-cancellation)
- [Analytics and observability](#analytics-and-observability)
- [Dataset import and evaluation](#dataset-import-and-evaluation)

## Feature flows

- [Semantic dish ranking](#semantic-dish-ranking)
- [Recommendations, memory and weather](#recommendations-memory-and-weather)
- [Shared orders](#shared-orders)
- [Voice ordering](#voice-ordering)
- [Meal scheduling](#meal-scheduling)

## Supabase foundation

```mermaid
flowchart TD
    A["After authorization, Agent 2 verifies the supplied Supabase MCP project and scope"] --> B["Inspect existing database, Auth settings and migration history"]
    B --> C["Apply versioned schema with pgvector, grants and RLS from the first migration"]
    C --> D["Audit policies and repeat the seed import"]
    D --> E["Test Supabase Auth, evaluator isolation and complete checkout"]
    D --> F["Test synthetic cosine ordering and empty-vector fallback"]
    E --> G{"All foundation evidence passes?"}
    F --> G
    G -->|No| H["Agent 2 repairs and reruns checks"]
    H --> G
    G -->|Yes| I["Record G1 PASS and release Agents 1 and 3"]
```

Supabase MCP is a development administration connection. Only Twiggy MCP serves customer tools. The [full handoff checklist](docs/superpowers/plans/2026-12-22-twiggy-master.md#foundation-handoff) also requires the deployed streaming smoke test. Live embedding generation follows G1.

## Identity and external MCP ordering

Genie starts with a signed-in web session and gets its own server-side MCP bearer. The public test endpoint gives the evaluator a separate synthetic identity with an isolated cart.

```mermaid
sequenceDiagram
    participant B as Genie browser
    participant A as App identity service
    participant S as Supabase Auth
    participant G as Genie controller
    participant C as External MCP client
    participant M as Twiggy MCP
    participant D as Commerce

    B->>A: Sign up or sign in
    A->>S: Authenticate web user
    S-->>A: Verified subject
    A->>A: Resolve unique Twiggy actor from verified subject
    A-->>B: First-party session
    B->>G: Send chat turn with session
    G->>A: Verify session and obtain scoped bearer
    A-->>G: Short-lived per-user MCP bearer
    G->>M: Call typed tool with server-side bearer
    M->>D: Dispatch under verified identity
    D-->>M: User-scoped result
    M-->>G: Structured result

    C->>A: POST /api/eval/token with test profile
    A->>D: Create fresh synthetic user and cart
    A-->>C: Return token
    alt Modern MCP
        C->>M: server/discover
    else Legacy MCP
        C->>M: initialize handshake
    end
    C->>M: tools/list and tools/call with bearer
    M->>D: Dispatch under test-user identity
    D-->>M: User-scoped result
    M-->>C: Typed result or error
```

An external order uses `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, and `preview_order` before approved `place_order` calls. `track_order` and `cancel_order` use the resulting order ID. The client is responsible for its human-facing approval UI. Commerce enforces ownership and the [checkout protocol](#checkout-and-recovery) for both clients.

## Row-level access

```mermaid
sequenceDiagram
    participant R as Web or Twiggy MCP request
    participant I as Identity service
    participant C as Commerce
    participant P as Supabase PostgreSQL
    R->>I: Present session or scoped Twiggy bearer
    I->>I: Verify and resolve customer or synthetic actor
    alt Invalid or expired
        I-->>R: Deny before commerce access
    else Verified
        I->>C: Trusted actor and operation
        C->>P: Begin transaction under restricted runtime role
        C->>P: Bind transaction-local actor
        C->>P: Execute authorized operation
        P->>P: Apply grants, RLS ownership and membership checks
        alt Allowed and business rules pass
            P-->>C: Permitted rows or pending change
            C->>P: Commit and clear local context
            C-->>R: Safe result
        else Hidden row, denied operation or failed validation
            C->>P: Roll back and clear local context
            C-->>R: Safe error without foreign data
        end
    end
```

Rebind on every transaction, including reconnects and status reads. Test actor A, actor B and missing identity on the same pooled connection after both commit and rollback. See the [policy matrix](ARCHITECTURE.md#database-access-and-identity).

## Genie chat and tool dispatch

```mermaid
flowchart TD
    A["Customer sends a signed-in turn"] --> B["Controller reads current cart, profile and turn state"]
    B --> C["Interpret intent and verify user-authored constraints"]
    C --> D{"Required detail unclear?"}
    D -->|"Yes"| E["Ask one focused question<br/>keep affected cart lines intact"]
    D -->|"No"| F{"What did the user authorize?"}
    F -->|"Browse or recommend"| R["Call search or menu tools<br/>rank eligible results"]
    F -->|"Build or edit cart"| W["Persist verified draft constraints<br/>call add or update tool"]
    F -->|"Review order"| P["Request a priced preview"]
    F -->|"Exact assent to active preview"| K["Run checkout approval flow"]
    F -->|"Track or cancel"| T["Resolve the order<br/>call track or cancel"]
    R --> S["Stream tool activity and committed results"]
    W --> S
    P --> S
    K --> S
    T --> S
    E --> S
    S --> U["Render reply, cart revision or order status"]
```

“Make it two” updates a clearly identified line to quantity two. “Yes, but make it two” runs the edit path and needs a fresh preview. The controller can apply a clear budget typed by the signed-in user. A budget Genie proposes needs the first-party approval control. Hinglish uses the same intent and constraint flow.

## Catalogue search and cart writes

```mermaid
flowchart TD
    A["Authenticated search or cart request"] --> B["Resolve user, cart version and current constraints"]
    B --> C{"Read or write?"}
    C -->|"Search or menu"| D["Match structured dish facts<br/>evaluate opening hours and prep plus travel ETA"]
    D --> E["Return typed eligible matches or menu availability"]
    E --> M["Genie may rerank eligible dish suggestions"]
    C -->|"Add or update"| F["Validate ownership, version and restaurant"]
    F --> G["Check each dish against diet, allergens,<br/>availability, ETA and payable budget"]
    G --> H{"Eligible and consistent?"}
    H -->|"Yes"| J["Commit cart and allowed constraint changes<br/>advance version and invalidate prior previews"]
    J --> K["Return authoritative cart and total"]
    H -->|"No"| L["Return typed rejection<br/>leave cart lines intact"]
```

- **Genie** records verified user constraints in a preceding draft update. “No peanuts” stays active if the add is rejected. An affected existing line blocks checkout until resolved.
- **External MCP writes** commit the submitted constraints and cart edits together. A rejection leaves both as they were.
- **Strict allergens** apply to adds, replacements, previews and placement. A known match or relevant unknown coverage blocks the line. Genie can flag the reason and offer an eligible swap.
- **Cart changes** carry the current version for edits. Switching restaurants in Genie needs explicit agreement. Emptying the cart keeps the draft constraints. The signed-in discard control starts a fresh personal draft with current profile rules.

## Checkout and recovery

The same commerce transaction handles checkout from Genie and external clients. The sequence starts after the customer has a cart to review.

```mermaid
sequenceDiagram
    actor U as Customer
    participant C as Genie controller or external client
    participant M as Twiggy MCP
    participant D as Commerce and PostgreSQL

    C->>M: preview_order
    M->>D: Validate cart and bind priced snapshot
    D-->>M: Confirmation ID and five-minute expiry
    M-->>C: Preview and total
    C-->>U: Show exact cart, total and delivery details
    U->>C: Approve the current preview
    C->>M: place_order with confirmation ID
    M->>D: Check owner, expiry, snapshot and business rules
    alt Preview is invalid or stale
        D-->>M: Typed rejection
        M-->>C: Refresh preview when checkout is possible
    else Valid preview totals above ₹2,000
        D-->>M: HIGH_VALUE_CONFIRMATION_REQUIRED and challenge
        M-->>C: Challenge and total
        C-->>U: Ask again for the exact total
        U->>C: Give separate approval
        C->>M: place_order with original ID and challenge
        M->>D: Revalidate and atomically commit order
        D-->>M: Order ID or typed rejection
        M-->>C: Placement result
    else Valid preview totals ₹2,000 or less
        D->>D: Atomically consume confirmation and create order
        D-->>M: Order ID
        M-->>C: Placement result
    end
    C-->>U: Show authoritative order or recovery action
```

The first call above ₹2,000 creates zero orders. Final placement consumes the confirmation, creates the order and its first status event, and clears the cart in one database transaction. The order is unique per confirmation. For a scheduled checkout, the first order state is `SCHEDULED`.

| If this happens | Recovery |
| --- | --- |
| Cart, delivery address, price, relevant profile restriction or restaurant availability changes | Revalidate and show a fresh preview when checkout is possible. The customer approves it again. |
| A response is lost after commit | Replay the original idempotency key to recover the same result. |
| The owner retries with only a consumed confirmation | Return `CONFIRMATION_CONSUMED` with the original order ID. |
| The caller lost the confirmation ID too | Use the owner-scoped `list_orders` result to reconcile the previous attempt before offering another checkout. |

## Order tracking and cancellation

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED: 2 minutes
    ACCEPTED --> PREPARING: 5 minutes
    PREPARING --> OUT_FOR_DELIVERY: 10 minutes
    OUT_FOR_DELIVERY --> DELIVERED: 16 minutes
    PLACED --> CANCELLED: Eligible customer cancellation
    ACCEPTED --> CANCELLED: Eligible customer cancellation
    DELIVERED --> [*]
    CANCELLED --> [*]
```

The simulated milestones are offsets from placement, with the scheduled-order delivery-window rule applied when relevant. Tracking and cancellation reconcile due transitions under the order lock. In the demo the cancellation window closes when `PREPARING` becomes due at five minutes.

```mermaid
flowchart LR
    C["Genie or MCP client"] -->|"track_order or cancel_order"| S["Order service<br/>verify owner and reconcile due states"]
    W["Simulator clock"] --> S
    S <--> DB[("Persisted state and status history")]
    S --> R["Return status on demand"]
    S --> P["App SSE when enabled<br/>initial snapshot, transitions, five-minute snapshots"]
    P --> V["Genie tracking card"]
    V -.->|"Reconnect and fetch current state"| S
```

Opened orders get a verified snapshot immediately. The streamed path sends status transitions as they happen and a fresh snapshot every five minutes while active, even if unchanged. Periodic updates stop after a terminal state.

## Analytics and observability

```mermaid
flowchart LR
    A["Browser turn or external request"] --> B["Genie, MCP and commerce operations"]
    B -->|"Correlated stage, timing and result code"| L["Structured logs<br/>request or trace ID"]
    B -->|"Search, impression or committed mutation"| E[("Product events in PostgreSQL")]
    L --> D["Diagnose one request<br/>latency, tool errors and model usage"]
    E --> F["Measure recommendation funnel<br/>shown, added, previewed, ordered"]
    E --> H["Preference signals<br/>when memory is enabled"]
    D --> J["Reproduce failure in evals"]
    F --> J
```

Product events use stable IDs and allowlisted metadata so retries can be deduplicated. Evaluation traffic is tagged. Analytics and logs carry opaque references without raw chats, audio, addresses, allergy profiles or credentials. The first deployed smoke test checks trace correlation, and the first search and checkout tests verify actual event capture.

## Dataset import and evaluation

```mermaid
flowchart LR
    A["Supplied dishes and restaurants"] --> B["Validate fields and preserve source IDs"]
    B --> C["Audit missing fields, display labels<br/>and 30-minute ETA coverage"]
    B --> D[("Seeded commerce database")]
    D -.->|"Separate refresh after G1"| V["Reviewed dish attributes and input hash"]
    V --> J1["OpenAI-compatible POST /embeddings<br/>Batch approved dish texts"]
    J1 --> K[("Private dish embeddings in the same database")]
    I["Supplied intent fixtures"] --> E["Eval runner<br/>fresh identity per case"]
    E -->|"Genie UI flow and real MCP calls"| F["Deployed-equivalent app"]
    F <--> D
    F --> G["Tool outcomes, approval evidence<br/>and actual cart or order state"]
    G --> H["Score success and violations<br/>measure tools, latency and cost"]
    H --> J["README results and failure rerun"]
```

Run at least 25 of the 40 supplied intents. Verify real-client MCP checkout and focused safety regressions alongside the measured intent run.

## Semantic dish ranking

```mermaid
flowchart TD
    A["Authenticated MCP discovery"] --> B["Filter by current hard constraints and payable total"]
    B --> C{"Any eligible candidates?"}
    C -->|No| D["Explain the constraint or clarify"]
    C -->|Yes| E{"Semantic flag on and safe soft preference?"}
    E -->|No| F["Keep eligible baseline order"]
    E -->|Yes| G["OpenAI-compatible POST /embeddings<br/>One sanitized preference outside the DB transaction"]
    G --> H{"Matching provider, model, revision and length<br/>with complete current coverage?"}
    H -->|No or timeout| F
    H -->|Yes| I["Recheck eligible IDs under RLS and rank by exact cosine distance"]
    I --> J["Use baseline order and dish ID for ties"]
    J --> K["Render verified cards and record safe ranking metadata"]
    F --> K
    K --> L["Revalidate all hard constraints on any write"]
```

With `ENABLE_SEMANTIC_SEARCH` off, skip request-time embedding calls. An explicit maintenance batch can prepare a new model before activation. A missing provider or embedding never drops a viable dish. Authorization and eligibility failures stop the operation. Preserve exact dish requests. Users’ allergy data and raw messages stay outside embedding calls. Test relevance and fallback separately from the supplied intent score.

## Recommendations, memory and weather

```mermaid
flowchart LR
    Q["Current request and profile"] --> F["Commerce filters for eligible dishes"]
    C["Catalogue and ETA facts"] --> F
    F --> R["Rank eligible results with optional semantic relevance"]
    H["Past orders and explicit preferences<br/>when memory is enabled"] --> R
    W["Local time and cached city weather<br/>when enabled"] --> R
    R --> G["Genie explains the match<br/>using verified catalogue facts"]
    G --> I["Record recommendation impression"]
```

A first-time customer gets results from the request and profile. Stale or unavailable weather falls back to ordinary ranking. Past choices and any semantic relevance score only affect ranking after hard filters run.

## Shared orders

```mermaid
sequenceDiagram
    actor H as Signed-in host
    actor G as Signed-in guest
    participant C as Group cart service
    participant O as Checkout flow

    H->>C: Create group cart for one restaurant
    C-->>H: Return revocable invite
    H-->>G: Share invite
    G->>C: Join group with authenticated account
    G->>C: Add or edit own lines
    C->>C: Check diner constraints, group exclusions and host budget
    C-->>G: Shared cart view or private rejection
    C-->>H: Updated cart revision
    H->>O: Preview group order as host
    O-->>H: Current group snapshot and payable total
    H->>O: Approve using standard checkout flow
    O-->>H: Order result
```

The host can remove a guest and their lines atomically. Guests can leave with their own lines. Any cart change invalidates the current preview. Guest-specific allergy and profile details stay private, and host-only approval is enforced in commerce.

## Voice ordering

```mermaid
flowchart LR
    A["Customer records a request"] --> B["Configured STT client<br/>POST /audio/transcriptions"]
    B --> C["Show editable transcript"]
    C --> D["Customer submits transcript"]
    D --> E["Same Genie turn, tools and cart"]
    E --> F["Stream text, tool activity and any preview"]
    F --> G["Configured TTS client<br/>POST /audio/speech"]
    F --> H["Visible checkout approval when needed"]
    B -.->|"Provider or recognition issue"| T["Text composer"]
    G -.->|"Playback unavailable"| T
```

Voice uses the current authenticated session and the same visible preview and user approval as text. Speech playback only reads the reply.

## Meal scheduling

```mermaid
flowchart TD
    A["Customer requests a future delivery"] --> B["Resolve local date and 30-minute delivery window"]
    B --> C["Quote ETA and compute dispatch time<br/>window start minus quoted ETA"]
    C --> D["Preview and use standard checkout approval"]
    D --> E["Persist SCHEDULED order and approved snapshot"]
    E --> F{"At dispatch, is the<br/>approved snapshot still valid?"}
    F -->|"Yes"| G["Enter PLACED once<br/>continue simulated lifecycle"]
    F -->|"Material change"| H["ACTION_REQUIRED<br/>request an updated preview and approval"]
    H --> I["Cancel at timeout<br/>if no fresh approval"]
    H -->|"Fresh review for a valid window"| D
    E -->|"Host cancels before dispatch"| I
```

The worker rechecks price, address, profile, availability and restaurant hours before dispatch. Delivery is due at the later of placement plus 16 minutes or the approved window start. The worker advances an already approved schedule without reusing an expired preview ID.
