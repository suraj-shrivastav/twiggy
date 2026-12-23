"""Conversations, turns, approval prompts and recommendation sets (DB_SCHEMA.md 22 to 26)."""

from alembic import op

revision = "0005"
down_revision = "0004"

ID = "id uuid PRIMARY KEY DEFAULT gen_random_uuid()"
NOW = "timestamptz NOT NULL DEFAULT now()"
ACTOR = "actor_id uuid NOT NULL REFERENCES twiggy.actors(id)"
ME = "(SELECT twiggy.current_actor())"
TURN = "REFERENCES twiggy.chat_turns(actor_id, turn_id)"

TABLES = {
    "conversations": f"""
        {ID}, {ACTOR}, created_at {NOW}, updated_at {NOW}, closed_at timestamptz,
        UNIQUE (id, actor_id)""",
    "chat_turns": f"""
        {ACTOR}, turn_id uuid NOT NULL, conversation_id uuid NOT NULL, ordinal bigint NOT NULL,
        input_digest text NOT NULL, context bytea, operation_refs bytea, safe_result bytea,
        last_seq bigint NOT NULL DEFAULT 0,
        state text NOT NULL DEFAULT 'pending'
            CHECK (state IN ('pending','completed','failed')),
        trace_id text NOT NULL, created_at {NOW}, finished_at timestamptz,
        lease_until timestamptz NOT NULL,
        PRIMARY KEY (actor_id, turn_id), UNIQUE (conversation_id, ordinal),
        FOREIGN KEY (conversation_id, actor_id) REFERENCES twiggy.conversations(id, actor_id)""",
    "approval_prompts": f"""
        {ID}, {ACTOR}, conversation_id uuid NOT NULL, offered_turn_id uuid NOT NULL,
        answered_turn_id uuid, confirmation_id uuid NOT NULL,
        step text NOT NULL CHECK (step IN ('review','high_value')),
        display_ref_digest text NOT NULL UNIQUE, credential_bundle bytea,
        state text NOT NULL DEFAULT 'active'
            CHECK (state IN ('active','processing','answered','declined','retired')),
        created_at {NOW}, expires_at timestamptz NOT NULL,
        UNIQUE (confirmation_id, step), UNIQUE (actor_id, answered_turn_id),
        CHECK (answered_turn_id IS DISTINCT FROM offered_turn_id),
        FOREIGN KEY (conversation_id, actor_id) REFERENCES twiggy.conversations(id, actor_id),
        FOREIGN KEY (actor_id, offered_turn_id) {TURN},
        FOREIGN KEY (actor_id, answered_turn_id) {TURN},
        FOREIGN KEY (confirmation_id, actor_id)
            REFERENCES twiggy.order_confirmations(id, owner_id)""",
    "recommendation_sets": f"""
        {ID}, {ACTOR}, turn_id uuid, created_at {NOW}, ranking_version text NOT NULL,
        mode text NOT NULL CHECK (mode IN ('structured','hybrid')),
        model_revision text, fallback_code text, UNIQUE (id, actor_id),
        FOREIGN KEY (actor_id, turn_id) {TURN}""",
    "recommendation_items": """
        recommendation_id uuid NOT NULL REFERENCES twiggy.recommendation_sets(id),
        dish_id text NOT NULL REFERENCES twiggy.dishes(id),
        rank int NOT NULL CHECK (rank >= 1),
        PRIMARY KEY (recommendation_id, dish_id), UNIQUE (recommendation_id, rank)""",
}

INDEXES = [
    "CREATE INDEX ON twiggy.conversations (actor_id, updated_at)",
    # One running turn per actor, so two tabs cannot write at once.
    "CREATE UNIQUE INDEX ON twiggy.chat_turns (actor_id) WHERE state = 'pending'",
    "CREATE UNIQUE INDEX ON twiggy.approval_prompts (conversation_id) "
    "WHERE state IN ('active','processing')",
    "CREATE INDEX ON twiggy.recommendation_sets (actor_id, created_at)",
]

# Updates are limited to the columns a transition changes. Owners and parents never move.
UPDATABLE = {
    "conversations": "updated_at, closed_at",
    "chat_turns": "operation_refs, safe_result, context, last_seq, state, finished_at",
    "approval_prompts": "state, answered_turn_id, credential_bundle",
}


def upgrade() -> None:
    op.execute("ALTER TABLE twiggy.order_confirmations ADD UNIQUE (id, owner_id)")
    for table, body in TABLES.items():
        op.execute(f"CREATE TABLE twiggy.{table} ({body})")
        op.execute(f"REVOKE ALL ON twiggy.{table} FROM PUBLIC")
        op.execute(f"ALTER TABLE twiggy.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE twiggy.{table} FORCE ROW LEVEL SECURITY")
        own = f"actor_id = {ME}"
        if table == "recommendation_items":
            own = (
                "EXISTS (SELECT 1 FROM twiggy.recommendation_sets s "
                f"WHERE s.id = recommendation_id AND s.actor_id = {ME})"
            )
        op.execute(f"GRANT SELECT, INSERT ON twiggy.{table} TO twiggy_actor")
        op.execute(
            f"CREATE POLICY {table}_twiggy_actor_select ON twiggy.{table} "
            f"FOR SELECT TO twiggy_actor USING ({own})"
        )
        op.execute(
            f"CREATE POLICY {table}_twiggy_actor_insert ON twiggy.{table} "
            f"FOR INSERT TO twiggy_actor WITH CHECK ({own})"
        )
        if table in UPDATABLE:
            op.execute(f"GRANT UPDATE ({UPDATABLE[table]}) ON twiggy.{table} TO twiggy_actor")
            op.execute(
                f"CREATE POLICY {table}_twiggy_actor_update ON twiggy.{table} "
                f"FOR UPDATE TO twiggy_actor USING ({own}) WITH CHECK ({own})"
            )
    for statement in INDEXES:
        op.execute(statement)
    op.execute(
        "ALTER TABLE twiggy.analytics_events "
        "ADD FOREIGN KEY (recommendation_id, actor_id) "
        "REFERENCES twiggy.recommendation_sets(id, actor_id), "
        "ADD FOREIGN KEY (recommendation_id, dish_id) "
        "REFERENCES twiggy.recommendation_items(recommendation_id, dish_id)"
    )
