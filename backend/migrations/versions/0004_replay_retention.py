"""Let the background worker erase the stored result of an expired replay."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("GRANT SELECT, UPDATE (result) ON twiggy.idempotency_results TO twiggy_worker")
    op.execute(
        "CREATE POLICY idempotency_results_twiggy_worker_select ON twiggy.idempotency_results "
        "FOR SELECT TO twiggy_worker USING (expires_at <= now())"
    )
    op.execute(
        "CREATE POLICY idempotency_results_twiggy_worker_update ON twiggy.idempotency_results "
        "FOR UPDATE TO twiggy_worker USING (expires_at <= now()) "
        "WITH CHECK (expires_at <= now() AND result IS NULL)"
    )
