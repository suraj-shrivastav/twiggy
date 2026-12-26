# Twiggy Genie architecture

How the deployed app is built. Behaviour and public contract are in [prd.md](prd.md).

## System overview

One FastAPI process serves the web app, the app API and the MCP endpoint. The web chat (Genie) and outside assistants reach the same commerce code, so every rule is enforced in one place.

```mermaid
flowchart LR
    Browser["Browser<br/>Next.js static app"]
    External["Outside assistant<br/>any MCP client"]

    subgraph App["One Docker service on Render"]
        direction TB
        API["App API<br/>sessions, CSRF, SSE"]
        Genie["Genie controller<br/>reads intent, calls tools,<br/>holds approval"]
        MCP["/mcp<br/>Streamable HTTP"]
        Commerce["Commerce services<br/>catalogue, cart, checkout, orders"]
        Jobs["Background loop<br/>order simulator, scheduled orders"]
    end

    Auth["Supabase Auth"]
    DB[("Supabase PostgreSQL<br/>row-level security, pgvector")]
    LLM["Chat model<br/>OpenAI-compatible API"]
    Other["Optional services<br/>embeddings, speech, Open-Meteo, OpenWeather"]

    Browser <-->|HTTPS| API
    API --> Auth
    API --> Genie
    API --> Commerce
    Genie <--> LLM
    Genie -->|short-lived bearer| MCP
    External -->|bearer| MCP
    MCP --> Commerce
    Jobs --> Commerce
    Commerce <--> DB
    Commerce -.-> Other
    Genie -.-> Other
```

| Part | Code | Owns |
| --- | --- | --- |
| Web app | `frontend/` | Landing page, sign-in, chat, cart, review and approval, orders, profile |
| App API | `backend/app/api/` | Web sessions, profile, catalogue, cart, orders, evaluator tokens |
| Genie | `backend/app/genie/` | Turning a message into tool calls, asking one question when unclear, approval |
| MCP server | `backend/app/mcp_server/` | Typed tools, per-request identity, typed errors |
| Commerce | `backend/app/commerce/` | Eligibility rules, cart versions, totals, previews, order placement |
| Background loop | `backend/app/core/jobs.py` | Moves simulated orders, places scheduled ones, drops expired tokens |

## OpenAI-compatible AI services

Chat, embeddings, speech-to-text and text-to-speech are configured separately, each with its own `*_BASE_URL`, `*_API_KEY` and `*_MODEL` (see [.env.example](.env.example)). A client uses only its own key, and nobody outside server configuration can change an endpoint. Only the chat model is required. When a provider fails, committed carts and orders are unaffected and MCP keeps working.

## Trust boundaries

| Boundary | What the application checks |
| --- | --- |
| Browser to API | Supabase Auth behind FastAPI. HttpOnly session cookie and CSRF token. The browser never holds database keys. |
| Genie to MCP | The server issues a short-lived bearer for the signed-in person. The model never sees it. |
| Outside client to MCP | Identity comes from the bearer on every request. No ID in a tool argument is trusted. |
| Model to controller | The model only proposes. Code validates each tool call against what the person said. Addresses, tokens and confirmation IDs stay in code. |
| Restaurant data to model | Descriptions and reviews, some of which carry injected instructions, never reach the model or any MCP result. |
| Commerce to database | Diet, allergen, budget, availability and approval are checked inside the order transaction. |

## Checkout sequence

```mermaid
sequenceDiagram
    actor Person
    participant Client as Web app or MCP client
    participant Commerce
    participant DB as PostgreSQL

    Client->>Commerce: preview_order
    Commerce->>DB: check cart, prices, rules, store snapshot
    Commerce-->>Client: total, address, ETA, confirmation_id (5 minutes)
    Client->>Person: show the review
    Person->>Client: approve
    Client->>Commerce: place_order(confirmation_id)
    Commerce->>DB: lock confirmation, recheck cart version and rules
    alt total above ₹2,000
        Commerce-->>Client: HIGH_VALUE_CONFIRMATION_REQUIRED + challenge
        Client->>Person: show the exact total again
        Person->>Client: approve again
        Client->>Commerce: place_order(confirmation_id, challenge)
    end
    Commerce->>DB: create order, consume confirmation (one transaction)
    Commerce-->>Client: order
```

- A confirmation works once. A cart change makes it stale.
- In the web chat only the Confirm button, or a message that is exactly an approval phrase (`yes`, `confirm`, `haan`…), places an order. A model's reading of a sentence never does.
- MCP enforces the two calls and the snapshot. Showing the review and collecting a real human yes is the outside client's job.

## Data model

27 tables in a private `twiggy` schema, created by the migrations in `backend/migrations/versions/`.

```mermaid
erDiagram
    actors ||--o| profiles : has
    actors ||--o{ addresses : saves
    actors ||--o{ carts : owns
    actors ||--o{ mcp_tokens : issues
    restaurants ||--o{ dishes : offers
    dishes ||--o{ dish_allergens : declares
    carts ||--o{ cart_items : holds
    dishes ||--o{ cart_items : chosen_as
    carts ||--o{ order_confirmations : previews
    order_confirmations ||--o| orders : places
    orders ||--o{ order_items : prices
    orders ||--o{ order_events : records
    actors ||--o{ conversations : chats
    conversations ||--o{ chat_turns : contains
    actors ||--o{ preferences : states
```

| Group | Tables |
| --- | --- |
| Identity | `actors`, `web_sessions`, `mcp_tokens`, `eval_rate_hits`, `profiles`, `addresses` |
| Catalogue | `cities`, `restaurants`, `dishes`, `dish_allergens`, `dish_embeddings` |
| Cart and order | `carts`, `cart_memberships`, `cart_items`, `order_confirmations`, `orders`, `order_revisions`, `order_items`, `order_events`, `idempotency_results` |
| Chat | `conversations`, `chat_turns`, `approval_prompts`, `recommendation_sets`, `recommendation_items` |
| Learning and analytics | `preferences`, `analytics_events` |

Money is integer paise. Column-level detail: [ER_DIAGRAM.md](ER_DIAGRAM.md) and [DB_SCHEMA.md](DB_SCHEMA.md), the design documents the migrations were built from.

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

## Deployment and state

```mermaid
flowchart LR
    Repo["GitHub main"] --> Build["Dockerfile<br/>builds the web app and the API"]
    Build --> Render["Render web service<br/>one process"]
    Render <--> DB[("Supabase")]
    Admin["Migrations and seed import<br/>run from a checkout"] --> DB
```

- All durable state is in PostgreSQL. A restart loses no order: due steps are worked out from stored times.
- One process. MCP sessions, the background loop and the live order feed live in its memory. A second process would need a shared channel, such as PostgreSQL `LISTEN`/`NOTIFY`.
- Health: `/api/health/live` and `/api/health/ready` (database and schema).

## Trade-offs

| Decision | Gained | Given up |
| --- | --- | --- |
| One process for web, API, MCP and jobs | One deploy, one origin, no queue to run | No horizontal scaling without moving feed and jobs out |
| Genie uses the same `/mcp` as outside clients | One set of rules, and the chat exercises the public contract on every turn | An extra HTTP hop per tool call |
| Approval is decided by code, not the model | An order cannot be placed by a misread sentence | Stricter wording: "go ahead" does not place an order |
| Hard rules inside the order transaction | A wrong model answer or a bad client cannot break diet, allergen or budget | More database round trips per action |
| Row-level security with a restricted role | A query bug cannot read another person's rows | Every transaction must bind the actor |
| Simulated delivery, no payments | The whole journey can be tested | Not a real ordering service |
| Unfinished extras behind switches, off by default | The graded path stays stable | Some features are in the code but not visible |
| Render instead of the planned Fly.io | Free hosting with Docker | A free service sleeps when idle and needs a monitor to stay awake |
| Any OpenAI-compatible model endpoint | The provider can change by configuration | No provider-specific features |
