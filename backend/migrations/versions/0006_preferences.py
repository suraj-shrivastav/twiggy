"""Likes and dislikes a person has said, so that later suggestions can follow them."""

from alembic import op

revision = "0006"
down_revision = "0005"

ME = "(SELECT twiggy.current_actor())"


def upgrade() -> None:
    op.execute(
        "CREATE TABLE twiggy.preferences ("
        "actor_id uuid NOT NULL REFERENCES twiggy.actors(id), "
        "term text NOT NULL CHECK (char_length(term) BETWEEN 1 AND 40), "
        "kind text NOT NULL CHECK (kind IN ('like','dislike')), "
        "created_at timestamptz NOT NULL DEFAULT clock_timestamp(), "
        "PRIMARY KEY (actor_id, term))"
    )
    op.execute("REVOKE ALL ON twiggy.preferences FROM PUBLIC")
    op.execute("ALTER TABLE twiggy.preferences ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE twiggy.preferences FORCE ROW LEVEL SECURITY")
    op.execute("GRANT SELECT, INSERT, DELETE ON twiggy.preferences TO twiggy_actor")
    op.execute("GRANT UPDATE (kind) ON twiggy.preferences TO twiggy_actor")
    own = f"actor_id = {ME}"
    op.execute(
        "CREATE POLICY preferences_twiggy_actor ON twiggy.preferences "
        f"FOR ALL TO twiggy_actor USING ({own}) WITH CHECK ({own})"
    )
