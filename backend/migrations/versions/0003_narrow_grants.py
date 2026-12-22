"""Limit updates and deletes to what each capability role's operations change."""

from alembic import op

revision = "0003"
down_revision = "0002"

# table, role, the only columns that role may update
COLUMNS = [
    ("web_sessions", "twiggy_identity", "provider_session, revoked_at"),
    (
        "orders",
        "twiggy_checkout",
        "status, updated_at, placed_at, next_action_at, action_deadline_at",
    ),
    (
        "order_confirmations",
        "twiggy_checkout",
        "state, challenge_digest, challenged_at, consumed_at",
    ),
]
DEAD = {
    "web_sessions": "expires_at <= now() OR revoked_at IS NOT NULL",
    "mcp_tokens": "expires_at <= now()",
}


def upgrade() -> None:
    for table, role, columns in COLUMNS:
        op.execute(f"REVOKE UPDATE ON twiggy.{table} FROM {role}")
        op.execute(f"GRANT UPDATE ({columns}) ON twiggy.{table} TO {role}")
    for table, predicate in DEAD.items():
        op.execute(
            f"ALTER POLICY {table}_twiggy_identity_delete ON twiggy.{table} USING ({predicate})"
        )
    # A stored replay is written once. Nothing in the request path changes or removes it.
    op.execute("REVOKE UPDATE, DELETE ON twiggy.idempotency_results FROM twiggy_actor")
    for command in ("update", "delete"):
        op.execute(
            f"DROP POLICY idempotency_results_twiggy_actor_{command} ON twiggy.idempotency_results"
        )
