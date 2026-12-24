"""Give one demo account a believable order history. Writes to the configured database."""

import argparse
import asyncio
import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.commerce.service import Commerce
from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
from app.core.crypto import Secrets
from app.core.settings import Settings
from app.core.tokens import resolve_bearer
from app.db.session import Database

INDIA = ZoneInfo("Asia/Kolkata")


Basket = list[tuple[str, int]]  # (dish id, quantity)


def basket(said: str) -> Basket:
    """Read the text D1,D2:2 as one of D1 and two of D2."""
    parts = (one.partition(":") for one in said.split(","))
    return [(dish_id, int(quantity or 1)) for dish_id, _, quantity in parts]


async def seed(baskets: dict[int, Basket], days: int) -> None:
    """`baskets` maps an India-time hour to what is ordered at that hour each day."""
    settings = Settings()
    assert settings.database_url, "DATABASE_URL is not set"
    db = Database(settings.database_url.get_secret_value())
    secrets = Secrets.from_settings(settings)
    me = await resolve_bearer(db, secrets, os.environ["TWIGGY_DEMO_TOKEN"])
    today = datetime.now(INDIA).date()
    for back in range(days, 0, -1):
        for hour, dishes in sorted(baskets.items()):
            at = datetime.combine(today - timedelta(days=back), time(hour), INDIA)

            def clock(at: datetime = at) -> datetime:
                return at

            shop = Commerce(db, secrets, clock=clock, environment=settings.app_env)
            for dish_id, quantity in dishes:
                await shop.add_to_cart(me, AddToCartInput(dish_id=dish_id, quantity=quantity))
            preview = await shop.preview_order(me, PreviewOrderInput())
            placed = await shop.place_order(
                me, PlaceOrderInput(confirmation_id=preview.confirmation_id)
            )
            if placed.order is None:
                raise SystemExit("This basket needs a second confirmation. Use a cheaper one.")
            print(f"placed {len(dishes)} dishes at {at:%d %b %H:%M}")
    await db.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lunch", required=True, help='ordered at 13:00, as "D1,D2:2"')
    parser.add_argument("--dinner", required=True, help='ordered at 20:00, as "D1,D2:2"')
    parser.add_argument("--days", type=int, default=4)
    parser.add_argument("--yes", action="store_true", help="really write")
    args = parser.parse_args()
    if not args.yes:
        raise SystemExit("This writes orders to the database. Add --yes to run it.")
    asyncio.run(seed({13: basket(args.lunch), 20: basket(args.dinner)}, args.days))


if __name__ == "__main__":
    main()
