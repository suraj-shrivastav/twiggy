import { ThemeToggle } from "@/components/ThemeToggle";
import { Orders } from "./orders/Orders";
import { useOrderSignals } from "./orders/signals";
import { useOrderFeed } from "./orders/useOrderFeed";
import { Conversation } from "./chat/Conversation";
import { Composer } from "./chat/Composer";
import { useCallback, useMemo, useState } from "react";
import { BookOpen, CalendarClock, RefreshCw, ShoppingBag } from "lucide-react";
import { Api } from "@/lib/api";
import type {
  Cart,
  Dish,
  Restaurant,
  ProfileView,
} from "@/lib/generated/contracts";
import { Shell } from "@/components/Shell";
import { Sheet } from "@/components/ui/Sheet";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { CartPanel } from "./cart/CartPanel";
import { useCheckout } from "./checkout/useCheckout";
import { useCart } from "./cart/useCart";
import { add, swap, update } from "./cart/state";
import { Results } from "./catalogue/Results";
import { note, useRestaurantName } from "./catalogue/restaurants";
import { ProfileMenu, type Panel } from "./account/ProfileMenu";

export function Workspace({
  api,
  profile,
  preferences,
  habits,
  access,
  signOut,
  notice,
  initialCart,
  voice,
  speech,
  scheduling,
  memory,
  tracking,
}: {
  api: Api;
  profile: ProfileView;
  preferences: React.ReactNode;
  habits?: React.ReactNode; // Set only when the server keeps taste memory.
  access: React.ReactNode;
  signOut: () => void;
  notice: string;
  initialCart?: Promise<Cart>;
  voice?: boolean;
  speech?: boolean;
  scheduling?: boolean;
  memory?: boolean;
  tracking?: boolean; // The server streams each order's progress.
}) {
  const {
    cart,
    pending,
    write,
    refresh,
    apply,
    disabled: syncing,
    busy,
    error,
    stale,
    status,
    retry,
  } = useCart(api, initialCart);
  // The chat owns the review; the cart panel draws it and sends its buttons back.
  const { state: checkout, report, control, actions } = useCheckout();
  const [locked, lock] = useState(false);
  const [browse, setBrowse] = useState(false);
  const disabled = syncing || locked;
  const [orders, setOrders] = useState<string | null>(() =>
    new URL(location.href).searchParams.get("order"),
  );
  // Counted again when an order changes here and when the orders are closed.
  const [changes, setChanges] = useState(0);
  const changed = useCallback(() => setChanges((n) => n + 1), []);
  // One feed for the page: the cards in the chat, the navbar's marks and the mascot.
  const feed = useOrderFeed(api, !!tracking);
  const fed = useMemo(
    () =>
      feed?.live
        ? Array.from(feed.snapshots.values(), (s) => s.order)
        : undefined,
    [feed],
  );
  const { arriving, booked } = useOrderSignals(api, changes, fed);
  function closeOrders() {
    changed();
    const url = new URL(location.href);
    url.searchParams.delete("order");
    history.replaceState(null, "", url);
    setOrders(null);
  }
  const [schedule, setSchedule] = useState(false);
  const [edit, setEdit] = useState(false);
  const [side, setSide] = useState<Panel>();
  const [target, setTarget] = useState<{ cart: Cart; id: string }>();
  const [choice, setChoice] = useState<{
    cart: Cart;
    dish: Dish;
    restaurant: Restaurant;
  }>();
  const name = useRestaurantName(api, cart?.restaurant_id);
  const outgoing =
    target?.cart === cart
      ? cart?.items.find((i) => i.dish_id === target?.id)
      : undefined;
  function choose(r: Restaurant, d: Dish) {
    if (!cart || disabled) return;
    note(api, r);
    if (
      outgoing ||
      (cart.restaurant_id && cart.restaurant_id !== r.restaurant_id)
    ) {
      setChoice({ cart, dish: d, restaurant: r });
      return;
    }
    void write(add(cart, d.dish_id));
  }
  const serviceable = !!profile.address?.serviceable;
  // A review needs somewhere to deliver: without it the button opens the preferences.
  const cartActions = useMemo(
    () => ({
      ...actions,
      open: () => (serviceable ? actions.open() : setEdit(true)),
    }),
    [actions, serviceable],
  );
  // While a cart write runs, the cart panel and its summary draw what it will leave.
  const shown = pending ?? cart;
  const count = shown?.items.reduce((sum, i) => sum + i.quantity, 0);
  const feedback = (
    <>
      {!busy && error && <p role="alert">{error}</p>}
      {stale && !busy && (
        <Button onClick={() => refresh()}>
          <RefreshCw />
          Refresh cart
        </Button>
      )}
      {!busy && !stale && retry && (
        <Button onClick={() => write(retry)}>Resolve previous change</Button>
      )}
    </>
  );
  const panel = (
    <>
      {feedback}
      {cart && (
        <CartPanel
          api={api}
          key={cart.cart_id + ":" + cart.cart_version}
          cart={cart}
          pending={pending}
          profile={profile}
          name={name}
          disabled={disabled}
          write={write}
          swap={(id, restaurant, dish) => {
            setTarget({ cart, id });
            if (restaurant && dish) setChoice({ cart, restaurant, dish });
          }}
          clearSwap={() => setTarget(undefined)}
          checkout={checkout}
          actions={cartActions}
          scheduling={scheduling}
        />
      )}
    </>
  );
  return (
    <Shell
      nav={
        <nav className="cluster" aria-label="Main">
          <div className="tabs">
            <Button
              variant="outline"
              className="pill"
              disabled={locked}
              onClick={() => setBrowse(true)}
            >
              <BookOpen />
              <span>Menus</span>
            </Button>
            <Button
              variant="outline"
              className="pill"
              disabled={locked}
              onClick={() => setOrders("")}
            >
              <ShoppingBag />
              <span>Orders</span>
              {arriving > 0 && (
                <i
                  className="live"
                  role="status"
                  aria-label={
                    arriving === 1
                      ? "1 order arriving"
                      : arriving + " orders arriving"
                  }
                />
              )}
            </Button>
            <Button
              variant="outline"
              className="pill"
              disabled={locked}
              onClick={() => setSchedule(true)}
            >
              <CalendarClock />
              <span>Schedules</span>
              {booked > 0 && (
                <b
                  className="count"
                  aria-label={
                    booked === 1
                      ? "1 scheduled order"
                      : booked + " scheduled orders"
                  }
                >
                  {booked}
                </b>
              )}
            </Button>
          </div>
          <ProfileMenu
            profile={profile}
            disabled={locked}
            habits={!!habits}
            open={(next) =>
              next === "preferences" ? setEdit(true) : setSide(next)
            }
            signOut={signOut}
          />
          <ThemeToggle />
        </nav>
      }
      cart={panel}
      summary={
        shown && !stale && checkout.review
          ? "Review order · " + inr(shown.total_paise)
          : shown && !stale
            ? count +
              " " +
              (count === 1 ? "item" : "items") +
              " · " +
              inr(shown.total_paise)
            : "Syncing"
      }
    >
      <div className="only-mobile">{feedback}</div>
      {notice && <p role="status">{notice}</p>}
      {cart && (
        <Conversation
          api={api}
          cart={cart}
          profile={profile}
          name={name}
          disabled={syncing}
          refresh={refresh}
          apply={apply}
          lock={lock}
          choose={choose}
          control={control}
          checkout={report}
          voice={voice}
          speech={speech}
          ordered={changed}
          track={setOrders}
          memory={memory}
          feed={feed}
        />
      )}
      {!cart && (
        <>
          <div className="scroll stack">
            <h1>What are you craving today?</h1>
          </div>
          <Composer send={() => {}} disabled starters />
        </>
      )}
      {cart && (
        <Sheet
          open={browse || !!outgoing}
          title={outgoing ? "Swap a dish" : "Browse menus"}
          size="large"
          close={() => {
            setBrowse(false);
            setTarget(undefined);
          }}
        >
          {feedback}
          {status && !error && <p role="status">{status}</p>}
          <Results
            key={
              JSON.stringify(cart.constraints) +
              cart.cart_id +
              outgoing?.dish_id
            }
            api={api}
            profile={profile}
            cart={cart}
            disabled={disabled}
            choose={choose}
            outgoing={outgoing}
          />
        </Sheet>
      )}
      {orders !== null && (
        <Sheet title="Your orders" size="large" close={closeOrders}>
          <Orders api={api} initialId={orders} />
        </Sheet>
      )}
      {schedule && (
        <Sheet
          title="Your schedules"
          size="large"
          close={() => {
            closeOrders();
            setSchedule(false);
          }}
        >
          <Orders
            api={api}
            initialId=""
            scheduled
            action={
              <Button
                disabled={disabled}
                onClick={() => {
                  closeOrders();
                  setSchedule(false);
                  // With dishes in the cart the next step is its review in the cart, where
                  // the time is set. With none, it is telling Genie what to order.
                  if (cart?.items.length) actions.open();
                  else
                    setTimeout(() =>
                      document
                        .querySelector<HTMLElement>(
                          '[aria-label="Message Genie"]',
                        )
                        ?.focus(),
                    );
                }}
              >
                <CalendarClock />
                {cart?.items.length
                  ? "Schedule this cart"
                  : "Schedule an order"}
              </Button>
            }
          />
        </Sheet>
      )}
      {edit && (
        <Sheet
          title="Your preferences"
          size="medium"
          close={() => setEdit(false)}
        >
          {preferences}
        </Sheet>
      )}
      {side && (
        <Sheet
          title={side === "habits" ? "Your food habits" : "MCP access"}
          size="medium"
          close={() => setSide(undefined)}
        >
          {side === "habits" ? habits : access}
        </Sheet>
      )}
      {choice && choice.cart === cart && (
        <Sheet
          title={outgoing ? "Swap this dish?" : "Change restaurant?"}
          close={() => setChoice(undefined)}
        >
          <div className="stack">
            {outgoing ? (
              <>
                <p>
                  Remove {outgoing.quantity} × {outgoing.name} ·{" "}
                  {inr(outgoing.line_total_paise)}
                </p>
                <p>
                  Add {outgoing.quantity} × {choice.dish.name} ·{" "}
                  {inr(choice.dish.price_paise)} each
                </p>
                {cart.items
                  .filter((i) => i !== outgoing)
                  .map((i) => (
                    <p key={i.dish_id}>
                      Keep {i.quantity} × {i.name}
                    </p>
                  ))}
              </>
            ) : (
              <p>
                Remove all {count} items from {name ?? cart.restaurant_id} and
                start with {choice.dish.name} from {choice.restaurant.name}?
              </p>
            )}
            <small>
              Twiggy will check the new total and your requirements before
              changing the cart.
            </small>
            <Button
              disabled={disabled}
              onClick={() => {
                const id = choice.dish.dish_id;
                void write(
                  outgoing
                    ? update(cart, swap(cart, outgoing.dish_id, id))
                    : add(cart, id, true),
                );
                setChoice(undefined);
                setTarget(undefined);
              }}
            >
              {outgoing ? "Swap to " + choice.dish.name : "Replace cart"}
            </Button>
            <Button variant="ghost" onClick={() => setChoice(undefined)}>
              Keep my cart
            </Button>
          </div>
        </Sheet>
      )}
    </Shell>
  );
}
