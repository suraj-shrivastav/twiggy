import { chatAvailable } from "@/lib/generated/routes";
import { Orders } from "./orders/Orders";
import { Conversation } from "./chat/Conversation";
import { useRef, useState, useEffect } from "react";
import { MapPin, UserRound, RefreshCw } from "lucide-react";
import { Api } from "@/lib/api";
import type {
  Cart,
  Dish,
  Restaurant,
  ProfileView,
  GetMenuResult,
} from "@/lib/generated/contracts";
import { Shell } from "@/components/Shell";
import { Sheet } from "@/components/ui/Sheet";
import { Button } from "@/components/ui/button";
import { inr } from "@/lib/money";
import { CartPanel } from "./cart/CartPanel";
import { useCart } from "./cart/useCart";
import { add, swap, update } from "./cart/state";
import { Results } from "./catalogue/Results";

export function Workspace({
  api,
  profile,
  settings,
  notice,
}: {
  api: Api;
  profile: ProfileView;
  settings: React.ReactNode;
  notice: string;
}) {
  const {
    cart,
    write,
    refresh,
    disabled: syncing,
    busy,
    error,
    stale,
    status,
    retry,
  } = useCart(api);
  const reviewControl = useRef<() => void>(null);
  const [locked, lock] = useState(false);
  const [browse, setBrowse] = useState(false);
  const disabled = syncing || locked;
  const [orders, setOrders] = useState<string | null>(() =>
    new URL(location.href).searchParams.get("order"),
  );
  function closeOrders() {
    const url = new URL(location.href);
    url.searchParams.delete("order");
    history.replaceState(null, "", url);
    setOrders(null);
  }
  const [edit, setEdit] = useState(false);
  const [target, setTarget] = useState<{ cart: Cart; id: string }>();
  const [choice, setChoice] = useState<{
    cart: Cart;
    dish: Dish;
    restaurant: Restaurant;
  }>();
  const [restaurant, setRestaurant] = useState<Restaurant>();
  const restaurantId = cart?.restaurant_id;
  useEffect(() => {
    if (!restaurantId) return;
    let live = true;
    api
      .request<GetMenuResult>(
        "/restaurants/" + encodeURIComponent(restaurantId) + "/menu?limit=1",
      )
      .then((data) => {
        if (live) setRestaurant(data.restaurant);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [api, restaurantId]);
  const name =
    restaurantId === restaurant?.restaurant_id ? restaurant?.name : undefined;
  const outgoing =
    target?.cart === cart
      ? cart?.items.find((i) => i.dish_id === target?.id)
      : undefined;
  function choose(r: Restaurant, d: Dish) {
    if (!cart || disabled) return;
    if (
      outgoing ||
      (cart.restaurant_id && cart.restaurant_id !== r.restaurant_id)
    ) {
      setChoice({ cart, dish: d, restaurant: r });
      return;
    }
    void write(add(cart, d.dish_id));
  }
  const count = cart?.items.reduce((sum, i) => sum + i.quantity, 0);
  const feedback = (
    <>
      {busy && <p role="status">Checking your cart…</p>}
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
          profile={profile}
          name={name}
          disabled={disabled}
          write={write}
          swap={(id, restaurant, dish) => {
            setTarget({ cart, id });
            if (restaurant && dish) setChoice({ cart, restaurant, dish });
          }}
          clearSwap={() => setTarget(undefined)}
          review={
            chatAvailable
              ? () => {
                  if (!profile.address?.serviceable) setEdit(true);
                  else reviewControl.current?.();
                }
              : undefined
          }
        />
      )}
    </>
  );
  return (
    <Shell
      nav={
        <div className="cluster">
          <Button
            variant="ghost"
            disabled={locked}
            onClick={() => setOrders("")}
          >
            Orders
          </Button>
          {chatAvailable && (
            <Button
              variant="ghost"
              disabled={locked}
              onClick={() => setBrowse(true)}
            >
              Menus
            </Button>
          )}
          <Button
            disabled={locked}
            variant="ghost"
            onClick={() => setEdit(true)}
            aria-label={"Profile, " + profile.city}
          >
            <MapPin />
            {profile.city}
            <UserRound />
          </Button>
        </div>
      }
      cart={panel}
      summary={
        cart && !stale
          ? count +
            " " +
            (count === 1 ? "item" : "items") +
            " · " +
            inr(cart.total_paise)
          : "Syncing"
      }
    >
      {chatAvailable && cart ? (
        <>
          <div className="only-mobile">{feedback}</div>
          <Conversation
            api={api}
            cart={cart}
            profile={profile}
            name={name}
            disabled={syncing}
            refresh={refresh}
            lock={lock}
            choose={choose}
            reviewControl={reviewControl}
          />
          {(browse || outgoing) && (
            <Sheet
              title={outgoing ? "Swap a dish" : "Browse menus"}
              close={() => {
                setBrowse(false);
                setTarget(undefined);
              }}
            >
              <Results
                api={api}
                profile={profile}
                cart={cart}
                disabled={disabled}
                choose={choose}
                outgoing={outgoing}
              />
            </Sheet>
          )}
        </>
      ) : (
        <div className="scroll stack">
          <div className="only-mobile">{feedback}</div>
          {notice && <p role="status">{notice}</p>}
          {status && !error && <p role="status">{status}</p>}
          {cart && (
            <>
              <h1>What are you craving today?</h1>
              {outgoing && (
                <Button variant="ghost" onClick={() => setTarget(undefined)}>
                  Cancel swap
                </Button>
              )}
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
            </>
          )}
        </div>
      )}
      {orders !== null && (
        <Sheet title="Your orders" close={closeOrders}>
          <Orders api={api} initialId={orders} />
        </Sheet>
      )}
      {edit && (
        <Sheet title="Your preferences" close={() => setEdit(false)}>
          {settings}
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
