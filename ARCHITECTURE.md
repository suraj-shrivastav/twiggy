# Twiggy Genie architecture

This is the proposed architecture for the [assignment build](prd.md). The [flow diagrams](FLOW_DIAGRAMS.md) show how the components coordinate during individual requests and orders.

## System overview

The Genie web app and external MCP clients use the same user-scoped commerce services. Genie turns a conversation into tool calls. Commerce validates and commits the resulting cart and order changes.

```mermaid
flowchart LR
    Browser["Customer browser<br/>Genie web UI"]
    External["External assistant<br/>or MCP Inspector"]
    Eval["Evaluation runner"]
    Dataset["Supplied restaurant<br/>and dish data"]

    subgraph App["One Docker runtime on Fly.io"]
        direction TB
        Web["FastAPI web surface<br/>Next.js assets, app API, SSE"]
        Identity["Session and token service"]
        Genie["Genie controller<br/>intent, tools, user approval"]
        MCP["/mcp endpoint<br/>Streamable HTTP"]
        Commerce["Shared commerce services<br/>catalogue, cart, checkout, orders"]
        Worker["Order simulator<br/>scheduled dispatch when enabled"]
        Adapters["Weather and speech adapters<br/>when enabled"]
        Rank["Eligible dish ranking"]
        Embeddings["Embedding adapter"]
        Refresh["Agent 2 batch refresh"]
        Import["Explicit seed import"]
    end

    Auth["Supabase Auth"]
    DB[("Supabase PostgreSQL<br/>RLS and pgvector")]
    Provider["Configured OpenAI-compatible embeddings"]
    Model["Configured chat model"]
    Weather["Open-Meteo"]
    STT["Configured transcription model"]
    TTS["Configured speech model"]

    Browser <-->|"HTTPS and app SSE"| Web
    External <-->|"MCP bearer"| MCP
    Eval -->|"Fresh test identity"| Identity
    Eval -.->|"Genie journey and MCP checks"| Web
    Eval -.->|"Contract checks"| MCP
    Web --> Identity
    Identity <--> Auth
    Identity --> DB
    Web -->|"Chat turns and approval events"| Genie
    Web -->|"Profile and order reads"| Commerce
    Genie <-->|"Model-safe context and tool proposals"| Model
    Genie -->|"Per-user bearer and typed calls"| MCP
    MCP -->|"Verified principal and typed inputs"| Commerce
    Commerce <--> DB
    Genie -->|"Eligible IDs and sanitized preference"| Rank
    Rank -->|"Recheck and rank under actor"| Commerce
    Rank --> Embeddings
    Embeddings <-->|"Allowlisted inputs only"| Provider
    Import -.->|"Changed validated dishes after G1"| Refresh
    Refresh <-->|"Dish inputs and vectors"| Embeddings
    Refresh -.->|"Restricted batch writer"| DB
    Worker -->|"Due transitions and dispatch"| Commerce
    Genie -->|"Context when enabled"| Adapters
    Web -->|"Voice when enabled"| Adapters
    Adapters --> Weather
    Adapters --> STT
    Adapters --> TTS
    Dataset --> Import
    Import --> DB
```

## Component responsibilities

| Component | Owns | Coordinates with |
| --- | --- | --- |
| **Genie web UI** | Signup and login screens, chat composer, readable tool activity, live cart, preview and confirmation, and tracking. | The app API for profile and checkout data. App SSE for chat and, when enabled, order updates. |
| **Identity service** | Validated web sessions, scoped MCP bearers, and fresh synthetic evaluator identities. | Supabase Auth for web identity. The application database for profile and token ownership. |
| **Genie controller** | Conversation context, verified user constraints, clarifying questions, tool dispatch, and the first-party approval state machine. | The LLM for interpretation and explanations. MCP for validated commerce operations. |
| **MCP endpoint** | Protocol compatibility, per-request authentication, typed inputs and outputs, and structured tool errors. | Commerce services for the same catalogue, cart, and order rules used by the app API. |
| **Commerce services** | Catalogue eligibility and ETA, cart versions, payable totals, previews, atomic order placement, and order ownership. | PostgreSQL for durable state. The simulator uses the same order transition rules as tracking and cancellation. |
| **Semantic ranking** | A3 orchestrates a soft preference and returns the same eligible IDs in ranked order. A2 owns the scoped query, current eligibility and vector storage. | A bounded shortlist from Twiggy MCP, a versioned embedding adapter and the normal structured fallback. |
| **Feature adapters** | Weather by city and speech input/output behind feature switches. | Open-Meteo and independently configured OpenAI-compatible speech clients. |
| **Import and evaluation** | Reproducible seed data, audited fields, supplied intent runs, and evidence for the grader. | The same deployed contracts used by customer flows. |

## OpenAI-compatible AI services

Each client reads its own `*_BASE_URL`, `*_API_KEY` and `*_MODEL` from server configuration. Append the operation path once to the complete API root. Use the selected key only for that client. The UI, end user and LLM cannot override endpoints or credentials. No automatic cross-provider retry or key fallback.

| Client | Required operation | Result consumed by Twiggy |
| --- | --- | --- |
| LLM | `POST /chat/completions` with messages, streaming and tool definitions | Text deltas, assembled tool proposals and usage when provided. The controller validates complete tool arguments. |
| Embeddings | `POST /embeddings` with `model` and `input` as one sanitized preference or an array of approved dish texts | Float vectors from `data`, mapped by each result's `index`. Validate count, indices, model, length and values before use. |
| STT | `POST /audio/transcriptions` with multipart file and model | Editable transcript text. Nothing executes until the user submits it. |
| TTS | `POST /audio/speech` with model, approved reply text, `TTS_VOICE` and `TTS_RESPONSE_FORMAT` | Audio bytes with the corresponding media type. Playback cannot initiate an order. |

Use the same first-party chat and voice routes across providers. Bound timeouts, normalize errors and record model, duration and available usage without content or secrets. Verify streaming, tool calls, embedding batches, individual queries, supported recording formats and voice playback separately.

The [embeddings client](https://developers.openai.com/api/reference/resources/embeddings/methods/create/) uses only `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` and `EMBEDDING_MODEL` for routing, authentication and model selection. Preserve the API root's version prefix. Validate every vector against `EMBEDDING_DIMENSIONS`. Send that count as the optional `dimensions` parameter only with `EMBEDDING_SEND_DIMENSIONS=true` for a supporting model. Use the model's native length otherwise. Keep the provider label and revision local.

## Identity and trust boundaries

| Boundary | Verified by the application |
| --- | --- |
| **Browser → web API** | FastAPI mediates built-in Supabase Auth. The browser holds a secure first-party session and uses CSRF-protected app actions. Authenticated user actions control draft discard, budget approval, and first-party checkout approval. |
| **Genie → MCP** | FastAPI derives a short-lived MCP bearer from the authenticated web session. The controller attaches it outside model arguments. |
| **External client → MCP** | Each request gets its identity from the bearer. The client presents the checkout preview and collects human approval. Commerce verifies the preview, cart version, expiry, and high-value challenge. |
| **LLM → controller** | The LLM proposes intent, tool arguments, and explanations. The controller validates them against the user turn and workflow state. Precise addresses, bearer credentials, confirmation IDs and challenges stay in trusted application code. |
| **Catalogue → model and MCP** | Import preserves source IDs and validates display labels. Tool results carry structured facts. Narrative fields such as restaurant descriptions stay outside model context and MCP responses. |
| **Commerce → PostgreSQL** | The transaction controls cart revisions, confirmation consumption and order creation. Safety policies enforce diet, declared allergens, order exclusions, budget and availability. |

The [checkout flow](FLOW_DIAGRAMS.md#checkout-and-recovery) shows exactly where approval stops and the order transaction begins. [Search and cart flows](FLOW_DIAGRAMS.md#catalogue-search-and-cart-writes) show how the backend applies hard constraints before a write.

## Database access and identity

Use one Supabase project for the selected environment. Built-in [Supabase Auth](https://supabase.com/docs/guides/auth/passwords) owns web credentials. Map the verified subject uniquely to an application actor. Synthetic evaluators have their own fresh actor with no web credential. Resolve a valid session or Twiggy bearer in the identity service before opening a commerce transaction. Restrict bootstrap operations such as identity lookup, token verification and synthetic account creation to dedicated operations. Never trust a principal from a request body, tool argument or model.

For direct SQLAlchemy/asyncpg queries, use a non-owner database role without superuser or `BYPASSRLS` privileges. Bind the verified actor to a [transaction-local setting](https://www.postgresql.org/docs/current/sql-set.html) on each new transaction. Policies reject missing, blank or invalid actor context. Do not assume an Auth subject propagates automatically into a direct database connection. Finish the transaction before external calls and rebind on the next transaction, including each SSE read. No arbitrary client SQL. Use RLS for isolation alongside application permissions and commerce checks.

| Data | Permitted access under RLS and grants |
| --- | --- |
| Profiles, addresses, personal carts and lines, orders and events | Owner reads and authorized writes only. Check parent ownership for children. Check both existing rows and proposed new ownership. |
| Sessions, bearers, confirmations, challenges, idempotency, approvals and turns | Restricted identity or commerce operations with scope and ownership checks. Return only safe projections to the requesting surface. |
| Shared carts and memberships | Active members read the permitted group view. Guests write their own lines. Host controls membership and checkout. Enforce removal immediately and keep private diner profiles separate. |
| Restaurants, dishes and dish embeddings | Authenticated commerce reads approved catalogue facts. Only internal ranking reads vectors. Import and refresh roles write their assigned tables. Browser and customer MCP callers have no direct table access. |
| Analytics, schedules and simulator state | Scoped event insertion and restricted reporting. A narrowly granted worker processes due records and authorized transitions. Customer reads use owned order views. |

Every application table gets grants and policies in its first migration, including tables added for extras. Use a private schema outside the browser Data API. Deny direct anonymous and authenticated client writes. Keep migration privileges, privileged Supabase keys and administrative MCP access out of request handling. Test with the actual runtime roles. [PostgreSQL role and owner semantics](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) and [Supabase RLS guidance](https://supabase.com/docs/guides/database/postgres/row-level-security) inform these boundaries.

## Dish vectors and ranking

- **G1 storage.** Install [pgvector](https://supabase.com/docs/guides/database/extensions/pgvector) as the `vector` extension in the commerce database. A private `dish_embeddings` table references the stable dish ID and records model revision, dimensions, input format version, input hash, vector and refresh timestamp. Use a unique dish/model-revision pair. Support the chosen dimension through validated metadata and vector length checks. A synthetic exact cosine test proves storage and retrieval before any provider is selected.
- **G2–G3 batch.** A3's adapter accepts reviewed names, cuisine and known structured attributes. A2's explicit refresh command batches changed hashes, validates model, vector length and finite nonzero values, and upserts successful rows. Identify each vector space by provider label, model ID, pinned revision and length. If an endpoint changes the underlying model, bump the revision even when its public alias stays the same. Stage the new batch independently, verify coverage and relevance, then switch query settings to the matching revision. Key rotation alone requires no rebuild. Keep import and normal application startup independent of embedding generation.
- **Query.** Genie obtains a shortlist through ordinary authenticated MCP tools. Only a sanitized food preference goes to the adapter. Commerce checks candidate IDs against current scope and rules and computes [exact cosine distance](https://github.com/pgvector/pgvector#querying) over compatible vectors. Use ascending distance, original position and dish ID. Return ranked IDs to the controller. Resolve cards from authoritative facts. The result is a permutation of the current eligible shortlist. No additional public endpoint, client vector access or approximate index is needed.
- **Degradation.** `ENABLE_SEMANTIC_SEARCH` defaults off. Keep structured order for exact requests, missing coverage, stale or invalid vectors, disabled providers, timeout and credit exhaustion. Propagate permission or eligibility errors. Never pass raw chats, user profiles, addresses, allergy lists, credentials or untrusted narrative to the embedding provider. Never persist query embeddings. See the [ranking flow](FLOW_DIAGRAMS.md#semantic-dish-ranking).

## Deployment and state

```mermaid
flowchart LR
    Source["Application source<br/>and dependency lockfiles"]
    Docker["Docker build<br/>FastAPI plus Next.js static export"]
    Local["Local container check"]
    Fly["Always-on Fly.io Machine"]
    Smoke["Deployed smoke test<br/>SSE over five minutes"]
    Seed["Explicit migration and import commands"]
    Admin["Agent 2 via project-scoped Supabase MCP"]
    DB[("Supabase PostgreSQL with RLS and pgvector")]
    Admin -.->|"Inspect and verify development schema"| DB
    Source --> Docker
    Docker --> Local
    Docker --> Fly
    Fly --> Smoke
    Seed --> DB
    Fly <--> DB
```

- **Day one** deploys the FastAPI skeleton from the Docker build and verifies the long-lived SSE connection. The Next.js static export is added to the runtime image as the web app lands.
- **Development administration.** After authorization, use the supplied [Supabase MCP connection](https://supabase.com/docs/guides/ai-tools/mcp) to inspect the intended development project and provision and verify the schema. Alembic owns migration history. Apply each revision once and verify a clean replay. Keep MCP-assisted operations consistent with those revisions. The customer-facing Twiggy MCP server has no administration tools or connection to Supabase MCP.
- **PostgreSQL** stores profiles, catalogue, versioned carts, confirmation and order records, lifecycle events, draft approvals, group membership, scheduled jobs, and product analytics. The order simulator reconciles its due transitions from persisted state.
- **Order feed.** With `ENABLE_LIVE_TRACKING=true`, each open page holds one `GET /api/orders/events` stream. Every place that changes an order tells an in-memory feed the owner and the order id after its commit, and the stream then reads that order as the signed-in person and sends it. **Limit:** the feed lives in the memory of one process, so a change made in one process reaches only the pages connected to that process. The deployment runs one process, as the order simulator already requires. A second process would need a shared channel, such as PostgreSQL `LISTEN`/`NOTIFY`. Nothing is lost when the feed misses a change: the stream sends each order in progress again at every interval, and a page that reconnects gets the latest state.
- **Product analytics** records searches, recommendation impressions, and committed cart and order outcomes. **Operational telemetry** correlates request timing, tool outcomes, model usage, and stream status. The [telemetry flow](FLOW_DIAGRAMS.md#analytics-and-observability) shows where each is emitted and read.
