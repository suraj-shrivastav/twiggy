# Twiggy Genie ER diagrams

**Design model for PRD v1.4.** The migrations in `backend/migrations/versions/` are the source of truth for the deployed schema. Read this alongside the [complete data dictionary](DB_SCHEMA.md), [RLS matrix](DB_SCHEMA.md#row-level-security) and [domain terms](GLOSSARY.md).

The diagrams cover **27 application tables** and a reference to Supabase's managed `auth.users`, shown as `auth_users`. The overview follows a personal order. The detailed views repeat shared entities at domain boundaries. All names refer to the same tables across views.

**Legend.** At either end of a relationship, `||` means exactly one, `o|` means zero or one, and `o{` means zero or many. Solid lines indicate that the parent key contributes to the child primary key. Dotted lines show other foreign keys. Selected columns highlight joins and constraints. Composite keys and write rules are specified in the [schema](DB_SCHEMA.md). Cardinalities describe allowable stored rows, including historical records.

[Identity](#identity-and-addresses) · [Catalogue](#catalogue-and-vectors) · [Carts](#drafts-and-shared-carts) · [Checkout](#checkout-and-order-history) · [Chat](#conversation-and-consent) · [Analytics](#recommendations-and-analytics)

## Overview

```mermaid
erDiagram
    auth_users o|..o| actors : identifies
    actors ||--o| profiles : configures
    actors ||..o{ carts : owns
    carts ||..|{ cart_memberships : includes
    cart_memberships ||--o{ cart_items : selects
    restaurants ||..o{ dishes : offers
    dishes ||--o{ cart_items : appears_in
    carts ||..o{ order_confirmations : previews
    carts ||..o| orders : produces
    order_confirmations ||..o| order_revisions : authorizes
    orders ||--|{ order_revisions : preserves
    order_revisions ||--|{ order_items : prices
    orders ||--|{ order_events : records
```

**How to read the checkout path.** One draft may have many previews. Each consumed preview authorizes at most one revision. A completed draft produces one order. Its first revision records the original approved terms. If scheduled delivery needs a new quote, the same order can gain another revision.

## Identity and addresses

[Tables 01–06](DB_SCHEMA.md#identity-and-customer-data) · [City reference](DB_SCHEMA.md#catalogue-and-vectors)

```mermaid
erDiagram
    auth_users o|..o| actors : maps_to
    actors ||--o| profiles : configures
    actors ||..o{ addresses : saves
    actors ||..o{ web_sessions : authenticates
    actors ||..o{ mcp_tokens : owns
    web_sessions o|..o{ mcp_tokens : bounds_delegated
    cities ||..o{ profiles : browsing_city
    cities ||..o{ addresses : delivery_city

    auth_users {
        uuid id PK
    }
    actors {
        uuid id PK
        uuid auth_user_id FK, UK
        enum kind
        timestamptz expires_at
        timestamptz disabled_at
    }
    profiles {
        uuid actor_id PK, FK
        text city FK
        enum diet
        bigint default_budget_paise
        bigint version
    }
    addresses {
        uuid id PK
        uuid actor_id FK
        text city FK
        bool is_default
        bigint version
    }
    web_sessions {
        uuid id PK
        uuid actor_id FK
        digest cookie_digest UK
        timestamptz expires_at
    }
    mcp_tokens {
        uuid id PK
        uuid actor_id FK
        uuid session_id FK
        enum kind
        digest token_digest UK
    }
    eval_rate_hits {
        uuid id PK
        digest source_key
        timestamptz occurred_at
    }
```

A customer has one Supabase subject. An evaluator has none. Both use actor IDs for row ownership. Only delegated tokens require a parent web session. The isolated rate-limit table is intentionally unrelated to customer records because admission precedes actor creation.

## Catalogue and vectors

[Tables 07–11](DB_SCHEMA.md#catalogue-and-vectors)

```mermaid
erDiagram
    cities ||..o{ restaurants : contains
    restaurants ||..o{ dishes : offers
    dishes ||--o{ dish_allergens : declares
    dishes ||--o{ dish_embeddings : represented_by

    cities {
        text name PK
        decimal anchor_lat
        decimal anchor_lng
        text timezone
    }
    restaurants {
        text id PK
        text city FK
        text cuisine
        bool is_open
        time opens_at
        time closes_at
    }
    dishes {
        text id PK
        text restaurant_id FK
        bigint price_paise
        enum veg_type
        enum allergen_coverage
        digest embedding_input_hash
    }
    dish_allergens {
        text dish_id PK, FK
        enum allergen PK
    }
    dish_embeddings {
        text dish_id PK, FK
        text model_revision PK
        int dimensions
        digest input_hash
        vector embedding
    }
```

A dish with zero allergen rows is eligible for an exclusion only when coverage is known. Vectors are optional per dish. The [OpenAI-compatible embedding settings](ARCHITECTURE.md#openai-compatible-ai-services) identify each stored vector space by provider, model, revision and length. Two revisions can coexist during a refresh. Reranking can change the order of eligible dishes, never the safety decision.

## Drafts and shared carts

[Tables 12–15](DB_SCHEMA.md#carts-and-diners)

```mermaid
erDiagram
    actors ||..o{ carts : owns
    actors ||..o{ cart_memberships : participates
    restaurants o|..o{ carts : supplies
    carts ||..|{ cart_memberships : includes
    carts ||..o{ cart_invites : issues
    carts ||..o{ cart_items : contains
    cart_memberships ||--o{ cart_items : selects
    restaurants ||..o{ cart_items : constrains
    dishes ||--o{ cart_items : identifies

    carts {
        uuid id PK
        uuid owner_id FK
        text restaurant_id FK
        enum kind
        enum state
        bigint version
        bigint max_total_paise
    }
    cart_memberships {
        uuid id PK
        uuid cart_id FK
        uuid actor_id FK
        enum role
        timestamptz ended_at
    }
    cart_invites {
        uuid id PK
        uuid cart_id FK
        digest code_digest UK
        timestamptz revoked_at
    }
    cart_items {
        uuid cart_id FK
        uuid membership_id PK, FK
        text restaurant_id FK
        text dish_id PK, FK
        int quantity
    }
```

Every active draft has one host membership. A personal draft starts with that membership only. Two guests can select the same dish as different lines. Their quantities and restrictions stay separate. A draft can be unbound only while it is a personal cart without items.

## Checkout and order history

[Tables 16–21](DB_SCHEMA.md#checkout-and-orders)

```mermaid
erDiagram
    actors ||..o{ order_confirmations : requests
    carts ||..o{ order_confirmations : quoted_for
    addresses ||..o{ order_confirmations : binds
    actors ||..o{ orders : owns
    carts ||..o| orders : yields
    restaurants ||..o{ orders : fulfills
    orders o|..o{ order_confirmations : reapproval_target
    order_confirmations ||..o| order_revisions : authorizes
    orders ||--|{ order_revisions : preserves
    order_revisions ||--|{ order_items : contains
    dishes ||..o{ order_items : source_dish
    cart_memberships ||..o{ order_items : original_diner
    orders ||--|{ order_events : tracks
    actors ||--o{ idempotency_results : scopes

    order_confirmations {
        uuid id PK
        uuid owner_id FK
        uuid cart_id FK
        uuid address_id FK
        uuid target_order_id FK
        bigint cart_version
        digest confirmation_digest UK
        enum state
        timestamptz expires_at
    }
    orders {
        uuid id PK
        uuid owner_id FK
        uuid cart_id FK, UK
        text restaurant_id FK
        enum status
        timestamptz next_action_at
    }
    order_revisions {
        uuid order_id PK, FK
        int revision PK
        uuid confirmation_id FK, UK
        bigint total_paise
        timestamptz dispatch_at
    }
    order_items {
        uuid order_id PK, FK
        int revision PK, FK
        int line_no PK
        text dish_id FK
        uuid membership_id FK
        bigint unit_price_paise
    }
    order_events {
        uuid order_id PK, FK
        bigint seq PK
        enum status
        timestamptz at
    }
    idempotency_results {
        uuid actor_id PK, FK
        text operation PK
        digest key_digest PK
        digest request_digest
    }
```

The initial preview has no target order. Only a replacement quote for an existing scheduled order sets that reference. A revision points to exactly one consumed confirmation. The order, first revision, items and initial event become visible together. Idempotency results also cover non-order operations, so their key is scoped to actor and operation.

## Conversation and consent

[Tables 22–24](DB_SCHEMA.md#genie-and-recommendations)

```mermaid
erDiagram
    actors ||..o{ conversations : owns
    actors ||--o{ chat_turns : submits
    conversations ||..o{ chat_turns : contains
    actors ||..o{ approval_prompts : receives
    conversations ||..o{ approval_prompts : displays
    chat_turns ||..o{ approval_prompts : offers
    chat_turns o|..o| approval_prompts : answers
    order_confirmations ||..o{ approval_prompts : binds

    conversations {
        uuid id PK
        uuid actor_id FK
        timestamptz closed_at
    }
    chat_turns {
        uuid actor_id PK, FK
        uuid turn_id PK
        uuid conversation_id FK
        bigint ordinal
        enum state
        bigint last_seq
    }
    approval_prompts {
        uuid id PK
        uuid actor_id FK
        uuid conversation_id FK
        uuid offered_turn_id FK
        uuid answered_turn_id FK
        uuid confirmation_id FK
        enum step
        digest display_ref_digest UK
    }
```

Both turn links use actor and turn ID. A prompt is offered by one turn and answered by at most one later turn. The first and second approval steps need different answers. There can be at most two Genie prompts per confirmation. Independent MCP checkout does not require a Genie conversation.

## Recommendations and analytics

[Tables 25–26](DB_SCHEMA.md#genie-and-recommendations) · [Table 27](DB_SCHEMA.md#analytics)

```mermaid
erDiagram
    actors ||..o{ recommendation_sets : receives
    chat_turns o|..o{ recommendation_sets : suggests
    recommendation_sets ||--|{ recommendation_items : ranks
    dishes ||--o{ recommendation_items : recommended_as
    actors ||..o{ analytics_events : generates
    recommendation_sets o|..o{ analytics_events : attributed_set
    recommendation_items o|..o{ analytics_events : attributed_item
    dishes o|..o{ analytics_events : concerns
    carts o|..o{ analytics_events : cart_context
    orders o|..o{ analytics_events : order_context

    recommendation_sets {
        uuid id PK
        uuid actor_id FK
        uuid turn_id FK
        text ranking_version
        enum mode
    }
    recommendation_items {
        uuid recommendation_id PK, FK
        text dish_id PK, FK
        int rank
    }
    analytics_events {
        uuid id PK
        uuid actor_id FK
        uuid operation_id
        enum event_type
        uuid recommendation_id FK
        text dish_id FK
        int rank
        uuid cart_id FK
        uuid order_id FK
        bool is_eval
    }
```

A displayed recommendation links to a ranked item through recommendation ID and dish ID. Search events may carry only a result count. An empty result creates no recommendation set. One set can lead to many events, while each displayed dish counts as an impression at most once per set.

## Access boundaries

| Path | Rule |
| --- | --- |
| Customer or evaluator → commerce | Resolve a verified actor for each transaction. Keep other actors' profiles, drafts and orders hidden. |
| Guest → shared draft | Show only the permitted group projection. Own lines are editable. Only the host may approve the shared order. |
| Order → approved terms | A revision is immutable. Subsequent menu, profile or address edits do not rewrite history. |
| Worker → due order | Limit access to reconciliation, scheduling and allowed transitions. |
| Catalogue → ranking | Read only approved inputs and eligible IDs. Keep vectors private. |

See the [per-table RLS rules](DB_SCHEMA.md#role-and-operation-matrix) for the full read, insert, update and delete policy inventory.
