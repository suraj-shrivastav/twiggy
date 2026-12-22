"""Let the runtime confirm which migration is applied."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("GRANT SELECT ON twiggy.alembic_version TO twiggy_worker")
