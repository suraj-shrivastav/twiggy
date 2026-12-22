"""Foundation: 21 tables, capability roles, forced row-level security (DB_SCHEMA.md)."""

from alembic import op

revision = "0001"
down_revision = None

ROLES = [
    "twiggy_app",
    "twiggy_actor",
    "twiggy_identity",
    "twiggy_limiter",
    "twiggy_checkout",
    "twiggy_worker",
    "twiggy_resolver",
]
ASSUMABLE = [
    "twiggy_actor",
    "twiggy_identity",
    "twiggy_limiter",
    "twiggy_checkout",
    "twiggy_worker",
]

DIETS = "('veg','jain','eggetarian','nonveg')"
ALLERGENS = "ARRAY['dairy','egg','gluten','peanut','shellfish','soy','tree_nut']::text[]"
STATUSES = (
    "('PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED',"
    "'SCHEDULED','ACTION_REQUIRED')"
)
MONEY = "bigint NOT NULL CHECK ({c} BETWEEN 0 AND 1000000000000)"


def money(column: str) -> str:
    return f"{column} " + MONEY.format(c=column)


ID = "id uuid PRIMARY KEY DEFAULT gen_random_uuid()"
NOW = "timestamptz NOT NULL DEFAULT now()"

TABLES: dict[str, str] = {
    "actors": f"""
        {ID}, kind text NOT NULL CHECK (kind IN ('customer','evaluator')),
        auth_user_id uuid UNIQUE REFERENCES auth.users(id),
        created_at {NOW}, expires_at timestamptz, disabled_at timestamptz,
        CHECK ((kind = 'customer') = (auth_user_id IS NOT NULL))""",
    "web_sessions": f"""
        {ID}, actor_id uuid NOT NULL REFERENCES twiggy.actors(id),
        cookie_digest text NOT NULL UNIQUE, csrf_digest text NOT NULL,
        provider_session bytea, created_at {NOW}, expires_at timestamptz NOT NULL,
        revoked_at timestamptz, UNIQUE (id, actor_id)""",
    "mcp_tokens": f"""
        {ID}, actor_id uuid NOT NULL REFERENCES twiggy.actors(id), session_id uuid,
        kind text NOT NULL CHECK (kind IN ('external','delegated','eval')),
        token_digest text NOT NULL UNIQUE, created_at {NOW},
        expires_at timestamptz NOT NULL, revoked_at timestamptz,
        FOREIGN KEY (session_id, actor_id)
            REFERENCES twiggy.web_sessions(id, actor_id) ON DELETE CASCADE,
        CHECK ((kind = 'delegated') = (session_id IS NOT NULL))""",
    "eval_rate_hits": f"""
        {ID}, source_key text NOT NULL, occurred_at {NOW}""",
    "cities": """
        name text PRIMARY KEY, anchor_lat double precision NOT NULL,
        anchor_lng double precision NOT NULL, timezone text NOT NULL""",
    "profiles": f"""
        actor_id uuid PRIMARY KEY REFERENCES twiggy.actors(id),
        city text NOT NULL REFERENCES twiggy.cities(name),
        diet text NOT NULL CHECK (diet IN {DIETS}),
        allergens text[] NOT NULL CHECK (allergens <@ {ALLERGENS}),
        {money("default_budget_paise")},
        version bigint NOT NULL DEFAULT 1, updated_at {NOW}""",
    "addresses": f"""
        {ID}, actor_id uuid NOT NULL REFERENCES twiggy.actors(id),
        city text NOT NULL REFERENCES twiggy.cities(name), label text NOT NULL,
        address_detail bytea NOT NULL,
        lat double precision NOT NULL CHECK (lat BETWEEN -90 AND 90),
        lng double precision NOT NULL CHECK (lng BETWEEN -180 AND 180),
        location_source text NOT NULL
            CHECK (location_source IN ('saved','locality_anchor','synthetic')),
        is_default boolean NOT NULL DEFAULT false, version bigint NOT NULL DEFAULT 1,
        created_at {NOW}, updated_at {NOW}, archived_at timestamptz,
        UNIQUE (id, actor_id)""",
    "restaurants": f"""
        id text PRIMARY KEY, city text NOT NULL REFERENCES twiggy.cities(name),
        name text NOT NULL, cuisine text NOT NULL,
        rating numeric(2,1) NOT NULL CHECK (rating BETWEEN 0 AND 5),
        price_band smallint NOT NULL CHECK (price_band BETWEEN 1 AND 4),
        lat double precision, lng double precision, opens_at time, closes_at time,
        is_open boolean NOT NULL, fallback_prep_minutes int CHECK (fallback_prep_minutes >= 0),
        active boolean NOT NULL DEFAULT true, updated_at {NOW},
        CHECK ((lat IS NULL) = (lng IS NULL)),
        CHECK ((opens_at IS NULL) = (closes_at IS NULL))""",
    "dishes": f"""
        id text PRIMARY KEY, restaurant_id text NOT NULL REFERENCES twiggy.restaurants(id),
        name text NOT NULL, {money("price_paise")},
        rating numeric(2,1) CHECK (rating BETWEEN 0 AND 5),
        available boolean NOT NULL DEFAULT true, updated_at {NOW},
        veg_type text CHECK (veg_type IN ('veg','egg','nonveg')), jain_friendly boolean,
        spice_level smallint CHECK (spice_level BETWEEN 0 AND 5),
        prep_minutes int CHECK (prep_minutes >= 0),
        allergen_coverage text NOT NULL CHECK (allergen_coverage IN ('known','unknown','invalid')),
        embedding_input_hash text, UNIQUE (restaurant_id, id)""",
    "dish_allergens": f"""
        dish_id text NOT NULL REFERENCES twiggy.dishes(id),
        allergen text NOT NULL CHECK (ARRAY[allergen] <@ {ALLERGENS}),
        PRIMARY KEY (dish_id, allergen)""",
    "dish_embeddings": f"""
        dish_id text NOT NULL REFERENCES twiggy.dishes(id), model_revision text NOT NULL,
        dimensions int NOT NULL CHECK (dimensions > 0), input_version text NOT NULL,
        input_hash text NOT NULL, embedding extensions.vector NOT NULL, refreshed_at {NOW},
        CHECK (extensions.vector_dims(embedding) = dimensions),
        CHECK (extensions.vector_norm(embedding) > 0),
        PRIMARY KEY (dish_id, model_revision)""",
    "carts": f"""
        {ID}, owner_id uuid NOT NULL REFERENCES twiggy.actors(id),
        restaurant_id text REFERENCES twiggy.restaurants(id),
        kind text NOT NULL CHECK (kind IN ('personal','shared')),
        state text NOT NULL CHECK (state IN ('active','discarded','ordered')),
        version bigint NOT NULL DEFAULT 1,
        max_total_paise bigint CHECK (max_total_paise BETWEEN 0 AND 1000000000000),
        cap_source text CHECK (cap_source IN ('typed','button','tightened')),
        group_exclusions text[] NOT NULL DEFAULT '{{}}' CHECK (group_exclusions <@ {ALLERGENS}),
        created_at {NOW}, updated_at {NOW}, closed_at timestamptz,
        CHECK (kind = 'personal' OR restaurant_id IS NOT NULL),
        CHECK (kind = 'shared' OR group_exclusions = '{{}}'),
        UNIQUE (id, owner_id), UNIQUE (id, restaurant_id)""",
    "cart_memberships": f"""
        {ID}, cart_id uuid NOT NULL REFERENCES twiggy.carts(id),
        actor_id uuid NOT NULL REFERENCES twiggy.actors(id),
        role text NOT NULL CHECK (role IN ('host','guest')), joined_at {NOW},
        ended_at timestamptz, draft_diet text CHECK (draft_diet IN {DIETS}),
        excluded_allergens text[] NOT NULL DEFAULT '{{}}'
            CHECK (excluded_allergens <@ {ALLERGENS}),
        max_eta_minutes int CHECK (max_eta_minutes >= 0), UNIQUE (cart_id, id)""",
    "cart_items": f"""
        cart_id uuid NOT NULL, membership_id uuid NOT NULL, restaurant_id text NOT NULL,
        dish_id text NOT NULL, quantity int NOT NULL CHECK (quantity BETWEEN 1 AND 1000),
        updated_at {NOW}, PRIMARY KEY (membership_id, dish_id),
        FOREIGN KEY (cart_id, membership_id) REFERENCES twiggy.cart_memberships(cart_id, id),
        FOREIGN KEY (cart_id, restaurant_id) REFERENCES twiggy.carts(id, restaurant_id),
        FOREIGN KEY (restaurant_id, dish_id) REFERENCES twiggy.dishes(restaurant_id, id)""",
    "order_confirmations": f"""
        {ID}, owner_id uuid NOT NULL, cart_id uuid NOT NULL, cart_version bigint NOT NULL,
        address_id uuid NOT NULL, address_version bigint NOT NULL,
        target_order_id uuid, expected_revision int,
        snapshot bytea NOT NULL, snapshot_digest text NOT NULL, {money("total_paise")},
        confirmation_digest text NOT NULL UNIQUE, challenge_digest text,
        state text NOT NULL
            CHECK (state IN ('pending','challenged','consumed','invalidated','expired')),
        created_at {NOW}, expires_at timestamptz NOT NULL, challenged_at timestamptz,
        consumed_at timestamptz,
        FOREIGN KEY (cart_id, owner_id) REFERENCES twiggy.carts(id, owner_id),
        FOREIGN KEY (address_id, owner_id) REFERENCES twiggy.addresses(id, actor_id),
        CHECK ((target_order_id IS NULL) = (expected_revision IS NULL))""",
    "orders": f"""
        {ID}, owner_id uuid NOT NULL, cart_id uuid NOT NULL UNIQUE,
        restaurant_id text NOT NULL REFERENCES twiggy.restaurants(id),
        status text NOT NULL CHECK (status IN {STATUSES}), created_at {NOW},
        updated_at {NOW}, placed_at timestamptz, next_action_at timestamptz,
        action_deadline_at timestamptz,
        FOREIGN KEY (cart_id, owner_id) REFERENCES twiggy.carts(id, owner_id),
        UNIQUE (id, owner_id)""",
    "order_revisions": f"""
        order_id uuid NOT NULL REFERENCES twiggy.orders(id), revision int NOT NULL,
        confirmation_id uuid NOT NULL UNIQUE REFERENCES twiggy.order_confirmations(id),
        approved_at {NOW}, restaurant_name text NOT NULL, destination bytea NOT NULL,
        constraints bytea NOT NULL, {money("subtotal_paise")}, {money("fees_paise")},
        {money("total_paise")}, eta_minutes int, window_start timestamptz,
        window_end timestamptz, dispatch_at timestamptz,
        CHECK (total_paise = subtotal_paise + fees_paise), PRIMARY KEY (order_id, revision)""",
    "order_items": f"""
        order_id uuid NOT NULL, revision int NOT NULL, line_no int NOT NULL,
        dish_id text NOT NULL REFERENCES twiggy.dishes(id),
        membership_id uuid NOT NULL REFERENCES twiggy.cart_memberships(id),
        dish_name text NOT NULL, quantity int NOT NULL CHECK (quantity > 0),
        {money("unit_price_paise")}, {money("line_total_paise")},
        CHECK (line_total_paise = quantity * unit_price_paise),
        PRIMARY KEY (order_id, revision, line_no),
        FOREIGN KEY (order_id, revision)
            REFERENCES twiggy.order_revisions(order_id, revision)""",
    "order_events": f"""
        order_id uuid NOT NULL REFERENCES twiggy.orders(id), seq bigint NOT NULL,
        status text NOT NULL CHECK (status IN {STATUSES}), at timestamptz NOT NULL,
        reason_code text, PRIMARY KEY (order_id, seq)""",
    "idempotency_results": f"""
        actor_id uuid NOT NULL REFERENCES twiggy.actors(id), operation text NOT NULL,
        key_digest text NOT NULL, request_digest text NOT NULL, result bytea,
        created_at {NOW}, expires_at timestamptz,
        PRIMARY KEY (actor_id, operation, key_digest)""",
    "analytics_events": f"""
        {ID}, actor_id uuid NOT NULL REFERENCES twiggy.actors(id), occurred_at {NOW},
        environment text NOT NULL, surface text NOT NULL, is_eval boolean NOT NULL,
        event_type text NOT NULL
            CHECK (event_type IN ('search','impression','add','swap','preview','order')),
        operation_id uuid NOT NULL, result_count int CHECK (result_count >= 0),
        recommendation_id uuid, dish_id text REFERENCES twiggy.dishes(id), rank int,
        cart_id uuid REFERENCES twiggy.carts(id), order_id uuid REFERENCES twiggy.orders(id),
        CHECK (event_type <> 'search' OR result_count IS NOT NULL)""",
}

INDEXES = [
    "CREATE INDEX ON twiggy.actors (expires_at) WHERE kind = 'evaluator'",
    "CREATE INDEX ON twiggy.web_sessions (actor_id, expires_at)",
    "CREATE INDEX ON twiggy.mcp_tokens (actor_id, expires_at)",
    "CREATE INDEX ON twiggy.eval_rate_hits (source_key, occurred_at)",
    "CREATE UNIQUE INDEX ON twiggy.addresses (actor_id) WHERE is_default AND archived_at IS NULL",
    "CREATE INDEX ON twiggy.restaurants (city, cuisine, rating, id)",
    "CREATE INDEX ON twiggy.dishes (restaurant_id, price_paise, id) WHERE available",
    "CREATE INDEX ON twiggy.dish_allergens (allergen, dish_id)",
    "CREATE INDEX ON twiggy.dish_embeddings (model_revision)",
    "CREATE UNIQUE INDEX ON twiggy.carts (owner_id) WHERE state = 'active' AND kind = 'personal'",
    "CREATE UNIQUE INDEX ON twiggy.cart_memberships (cart_id) "
    "WHERE role = 'host' AND ended_at IS NULL",
    "CREATE UNIQUE INDEX ON twiggy.cart_memberships (cart_id, actor_id) WHERE ended_at IS NULL",
    "CREATE INDEX ON twiggy.cart_memberships (actor_id, cart_id) WHERE ended_at IS NULL",
    "CREATE INDEX ON twiggy.cart_items (cart_id)",
    "CREATE UNIQUE INDEX ON twiggy.order_confirmations (cart_id) "
    "WHERE state IN ('pending','challenged') AND target_order_id IS NULL",
    "CREATE INDEX ON twiggy.order_confirmations (owner_id, expires_at)",
    "CREATE INDEX ON twiggy.orders (owner_id, created_at, id)",
    "CREATE INDEX ON twiggy.orders (next_action_at, id) "
    "WHERE status NOT IN ('DELIVERED','CANCELLED')",
    "CREATE INDEX ON twiggy.idempotency_results (expires_at)",
    "CREATE UNIQUE INDEX ON twiggy.analytics_events (actor_id, operation_id, event_type) "
    "WHERE event_type <> 'impression'",
    "CREATE INDEX ON twiggy.analytics_events (actor_id, occurred_at)",
]

ME = "(SELECT twiggy.current_actor())"
OWN_ORDER = f"EXISTS (SELECT 1 FROM twiggy.orders o WHERE o.id = order_id AND o.owner_id = {ME})"
OWN_LINE = (
    "EXISTS (SELECT 1 FROM twiggy.cart_memberships m JOIN twiggy.carts c ON c.id = m.cart_id "
    f"WHERE m.id = membership_id AND m.actor_id = {ME} AND m.ended_at IS NULL "
    "AND c.state = 'active')"
)


def grant(table: str, role: str, commands: str, using: str = "true", check: str | None = None):
    """One explicit grant and one policy per command; anything omitted is denied."""
    check = check or using
    for letter in commands.split():
        name = {"R": "SELECT", "I": "INSERT", "U": "UPDATE", "D": "DELETE"}[letter[0]]
        columns = f" ({letter[2:-1]})" if "(" in letter else ""
        clauses = {
            "SELECT": f"USING ({using})",
            "INSERT": f"WITH CHECK ({check})",
            "UPDATE": f"USING ({using}) WITH CHECK ({check})",
            "DELETE": f"USING ({using})",
        }[name]
        op.execute(f"GRANT {name}{columns} ON twiggy.{table} TO {role}")
        op.execute(
            f"CREATE POLICY {table}_{role}_{name.lower()} ON twiggy.{table} "
            f"FOR {name} TO {role} {clauses}"
        )


def create_roles() -> None:
    for role in ROLES:
        op.execute(
            f"""DO $$ BEGIN CREATE ROLE {role} NOLOGIN NOINHERIT;
                EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL; END $$"""
        )
    for role in ASSUMABLE:
        op.execute(f"GRANT {role} TO twiggy_app WITH INHERIT FALSE, SET TRUE")
    # Cart and checkout operations include everything an actor may do.
    op.execute("GRANT twiggy_actor TO twiggy_checkout WITH INHERIT TRUE, SET FALSE")
    op.execute("GRANT twiggy_resolver TO CURRENT_USER WITH INHERIT FALSE, SET TRUE")


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS extensions")
    op.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions")
    create_roles()
    op.execute("REVOKE ALL ON SCHEMA twiggy FROM PUBLIC")
    for role in [*ASSUMABLE, "twiggy_resolver"]:
        op.execute(f"GRANT USAGE ON SCHEMA twiggy, extensions TO {role}")
    for table, body in TABLES.items():
        op.execute(f"CREATE TABLE twiggy.{table} ({body})")
        op.execute(f"REVOKE ALL ON twiggy.{table} FROM PUBLIC")
        op.execute(f"ALTER TABLE twiggy.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE twiggy.{table} FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE twiggy.order_confirmations ADD FOREIGN KEY (target_order_id, owner_id) "
        "REFERENCES twiggy.orders(id, owner_id)"
    )
    for statement in INDEXES:
        op.execute(statement)

    # The only way policies learn who is acting: an existing, enabled, unexpired actor.
    op.execute(
        """CREATE FUNCTION twiggy.current_actor() RETURNS uuid
           LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog AS $$
             SELECT a.id FROM twiggy.actors a
             WHERE a.id = nullif(current_setting('twiggy.actor_id', true), '')::uuid
               AND a.disabled_at IS NULL AND (a.expires_at IS NULL OR a.expires_at > now())
           $$"""
    )
    grant("actors", "twiggy_resolver", "R")
    op.execute("GRANT CREATE ON SCHEMA twiggy TO twiggy_resolver")
    op.execute("ALTER FUNCTION twiggy.current_actor() OWNER TO twiggy_resolver")
    op.execute("REVOKE CREATE ON SCHEMA twiggy FROM twiggy_resolver")
    op.execute("SET LOCAL ROLE twiggy_resolver")
    op.execute("REVOKE ALL ON FUNCTION twiggy.current_actor() FROM PUBLIC")
    op.execute(
        "GRANT EXECUTE ON FUNCTION twiggy.current_actor() "
        "TO twiggy_actor, twiggy_checkout, twiggy_worker"
    )
    op.execute("RESET ROLE")

    own = f"actor_id = {ME}"
    owned = f"owner_id = {ME}"
    grant("actors", "twiggy_actor", "R", f"id = {ME}")
    # Identity is reached only through exact credential lookups in app.core.
    grant("actors", "twiggy_identity", "R I U(disabled_at)")
    grant("web_sessions", "twiggy_identity", "R I U D")
    grant("mcp_tokens", "twiggy_identity", "R I U(revoked_at) D")
    grant("eval_rate_hits", "twiggy_limiter", "R I D")
    grant("profiles", "twiggy_actor", "R I U", own)
    grant("addresses", "twiggy_actor", "R I U", own)
    for table in ("cities", "restaurants", "dishes", "dish_allergens"):
        grant(table, "twiggy_actor", "R", f"{ME} IS NOT NULL")
        grant(table, "twiggy_worker", "R")
    grant("dish_embeddings", "twiggy_checkout", "R", f"{ME} IS NOT NULL")
    grant("carts", "twiggy_actor", "R I U", owned)
    grant(
        "cart_memberships",
        "twiggy_actor",
        "R I U",
        own,
        f"{own} AND EXISTS (SELECT 1 FROM twiggy.carts c WHERE c.id = cart_id)",
    )
    grant("cart_items", "twiggy_actor", "R I U D", OWN_LINE)
    grant("idempotency_results", "twiggy_actor", "R I U D", own)
    grant("analytics_events", "twiggy_actor", "I", own)
    for table in ("orders",):
        grant(table, "twiggy_actor", "R", owned)
    for table in ("order_revisions", "order_items", "order_events"):
        grant(table, "twiggy_actor", "R", OWN_ORDER)
    grant("order_confirmations", "twiggy_checkout", "R I U", owned)
    grant("orders", "twiggy_checkout", "I U", owned)
    for table in ("order_revisions", "order_items", "order_events"):
        grant(table, "twiggy_checkout", "I", OWN_ORDER)
    # The worker advances due orders and can change nothing else.
    grant(
        "orders",
        "twiggy_worker",
        "R U(status,updated_at,placed_at,next_action_at,action_deadline_at)",
    )
    grant("order_revisions", "twiggy_worker", "R")
    grant("order_events", "twiggy_worker", "R I")

    op.execute(
        """DO $$ DECLARE r text; BEGIN
             FOREACH r IN ARRAY ARRAY['anon','authenticated'] LOOP
               IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
                 EXECUTE format('REVOKE ALL ON SCHEMA twiggy FROM %I', r);
                 EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA twiggy FROM %I', r);
               END IF;
             END LOOP;
           END $$"""
    )
