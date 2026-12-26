import { CloseCart } from "@/components/Shell";
import { CartArt } from "@/components/Art";
import { useContext, useState } from "react";
import {
  ArrowUpRight,
  Minus,
  Plus,
  Trash2,
  Clock,
  Leaf,
  Wallet,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/Sheet";
import type { Api } from "@/lib/api";
import { useRepairMenu } from "./repair";
import type {
  Cart,
  ProfileView,
  Dish,
  Restaurant,
} from "@/lib/generated/contracts";
import { inr, paise } from "@/lib/money";
import { diets } from "../account/ProfileForm";
import { canChoose, budget, discard, edit, update, type Write } from "./state";
import { Checkout } from "../checkout/Checkout";
import type { CheckoutControl, CheckoutState } from "../checkout/useCheckout";
const blockers: Record<string, string> = {
  ALLERGEN_BLOCKED: "A dish has an allergen you avoid",
  DIET_BLOCKED: "A dish does not fit your diet",
  DISH_UNAVAILABLE: "A dish is no longer available",
  RESTAURANT_CLOSED: "The restaurant is closed",
  BUDGET_EXCEEDED: "The total is over your order limit",
  ETA_EXCEEDED: "Delivery would take longer than your limit",
};
// What is wrong with a dish already in the cart, to follow its name.
function problem(cart: Cart, dish: Dish) {
  if (dish.availability === "UNAVAILABLE") return "is unavailable";
  const { diet, excluded_allergens: excluded } = cart.constraints;
  const avoided = dish.allergens?.filter((a) => excluded?.includes(a)) ?? [];
  if (avoided.length)
    return (
      "contains " +
      avoided.join(", ").replaceAll("_", " ") +
      ", which you avoid"
    );
  if (diet && diet !== "nonveg" && dish.veg_type === "nonveg")
    return "is not vegetarian";
  return "is outside your diet or allergens";
}
export function Constraints({
  cart: c,
  profile,
}: {
  cart: Cart;
  profile: ProfileView;
}) {
  const exclusions = Array.from(
    new Set([
      ...profile.allergens,
      ...(c.constraints.excluded_allergens ?? []),
    ]),
  );
  return (
    <section className="requirements">
      <h3>Your requirements</h3>
      <p>
        <Leaf />
        {diets[c.constraints.diet ?? profile.diet]}
      </p>
      {!!exclusions.length && (
        <p>Avoid {exclusions.join(", ").replaceAll("_", " ")}</p>
      )}
      <p>
        <Wallet />
        Order cap · Up to {inr(c.max_total_paise)}
      </p>
      {c.constraints.max_eta_minutes != null && (
        <p>
          <Clock />
          Within {c.constraints.max_eta_minutes} min
        </p>
      )}
    </section>
  );
}
export function CartPanel({
  api,
  cart,
  pending,
  profile,
  name,
  disabled,
  write,
  checkout,
  actions,
  scheduling,
  swap,
  clearSwap,
}: {
  api: Api;
  cart: Cart; // The cart the server last sent.
  pending?: Cart; // While a write runs: the cart it should leave, drawn in its place.
  profile: ProfileView;
  name?: string;
  disabled: boolean;
  write: (w: Write) => void;
  checkout: CheckoutState; // What the chat reports about the review of this cart.
  actions: CheckoutControl;
  scheduling?: boolean; // The order time can be chosen on the review.
  swap: (id: string, restaurant?: Restaurant, dish?: Dish) => void;
  clearSwap: () => void;
}) {
  // The menu is read for the server's cart. A write that runs changes nothing in it.
  const repair = useRepairMenu(api, cart, profile);
  const c = pending ?? cart;
  const menu = repair?.menu;
  const close = useContext(CloseCart);
  const [confirm, setConfirm] = useState(false),
    [cap, setCap] = useState("");
  const proposed = paise(cap);
  // While a review is read again, the one it replaces holds the checkout's place.
  const reviewed =
    checkout.review ?? (checkout.updating ? checkout.previous : undefined);
  return (
    <div className="cart">
      <section className="tile">
        <CartArt empty={!c.items.length} />
        <h2 className="rail-title">Your cart</h2>
        {c.restaurant_id && <h3>{name ?? c.restaurant_id}</h3>}
        {!c.items.length && (
          <p className="meta">
            Your cart is empty. Choose a dish to start your meal.
          </p>
        )}
        {c.items.map((i) => {
          const current = menu?.dishes.find((d) => d.dish_id === i.dish_id);
          const blocked = current && current.availability !== "AVAILABLE";
          const alternative =
            blocked &&
            menu?.restaurant.is_open &&
            !c.blockers.includes("RESTAURANT_CLOSED")
              ? menu.dishes.find(
                  (d) => d.dish_id !== i.dish_id && canChoose(c, d, i),
                )
              : undefined;
          return (
            <div className="line" key={i.dish_id}>
              <div className="row">
                <strong>{i.name}</strong>
                <b>{inr(i.line_total_paise)}</b>
              </div>
              {blocked && (
                <p role="alert">
                  {i.name} {problem(c, current)}. Remove or swap this dish.
                </p>
              )}
              {menu && alternative && (
                <Button
                  variant="outline"
                  disabled={disabled}
                  onClick={() => {
                    close();
                    swap(i.dish_id, menu.restaurant, alternative);
                  }}
                >
                  Try {alternative.name} · {inr(alternative.price_paise)} each
                </Button>
              )}
              <div className="row">
                <div className="stepper">
                  <Button
                    variant="ghost"
                    aria-label={"Decrease " + i.name}
                    disabled={disabled || i.quantity === 1}
                    onClick={() => write(edit(c, i.dish_id, i.quantity - 1))}
                  >
                    <Minus />
                  </Button>
                  {i.quantity}
                  <Button
                    variant="ghost"
                    aria-label={"Increase " + i.name}
                    disabled={
                      disabled ||
                      !!c.blockers.length ||
                      c.total_paise + i.unit_price_paise > c.max_total_paise
                    }
                    onClick={() => write(edit(c, i.dish_id, i.quantity + 1))}
                  >
                    <Plus />
                  </Button>
                </div>
                <Button
                  variant="ghost"
                  disabled={disabled}
                  aria-label={"Swap " + i.name}
                  onClick={() => {
                    close();
                    swap(i.dish_id);
                  }}
                >
                  Swap
                </Button>
                <Button
                  variant="ghost"
                  disabled={disabled}
                  aria-label={"Remove " + i.name}
                  onClick={() => write(edit(c, i.dish_id, 0))}
                >
                  <Trash2 />
                </Button>
              </div>
            </div>
          );
        })}
        {repair && !menu && (
          <p role="status">
            Could not verify individual dishes. Refresh the cart or check the
            menu.
          </p>
        )}
        {c.blockers.map((b) => (
          <p key={b} role="alert">
            {blockers[b] ?? b.replaceAll("_", " ").toLowerCase()} · Adjust your
            cart before review.
          </p>
        ))}
      </section>
      <section className="tile">
        <Constraints cart={c} profile={profile} />
        <details>
          <summary>Manage draft</summary>
          <div className="stack">
            <label>
              New order cap (₹)
              <input
                value={cap}
                inputMode="decimal"
                onChange={(e) => setCap(e.target.value)}
              />
            </label>
            {proposed !== null && proposed > c.max_total_paise ? (
              <Button
                variant="outline"
                disabled={disabled}
                onClick={() => write(budget(c, proposed))}
              >
                Approve cap of {inr(proposed)}
              </Button>
            ) : (
              <small>Enter a higher cap for this draft only.</small>
            )}
            {c.items.length > 0 && (
              <Button
                variant="outline"
                disabled={disabled}
                onClick={() => write(update(c, []))}
              >
                Empty cart, keep requirements
              </Button>
            )}
            <Button
              variant="ghost"
              disabled={disabled}
              onClick={() => setConfirm(true)}
            >
              Discard draft
            </Button>
          </div>
        </details>
      </section>
      {confirm && (
        <Sheet title="Discard this draft?" close={() => setConfirm(false)}>
          <p>
            Remove all items and temporary requirements. Your saved preferences
            stay.
          </p>
          <Button
            variant="destructive"
            disabled={disabled}
            onClick={() => {
              clearSwap();
              setConfirm(false);
              write(discard(c));
            }}
          >
            Discard and start over
          </Button>
        </Sheet>
      )}
      <footer className="tile">
        {reviewed ? (
          <Checkout
            review={reviewed}
            cart={c}
            updating={!checkout.review}
            actions={actions}
            disabled={disabled || checkout.busy}
            scheduling={scheduling}
          />
        ) : (
          <>
            {!!c.items.length && (
              <>
                <div className="row meta">
                  Fees<span>{inr(c.fees_paise)}</span>
                </div>
                <p className="meta">
                  {c.eta_minutes == null
                    ? "ETA unavailable"
                    : c.eta_minutes + " min estimate"}
                </p>
              </>
            )}
            <div className="row">
              <h2>Total</h2>
              <strong className="total">{inr(c.total_paise)}</strong>
            </div>
            {checkout.expired && (
              <p className="meta">The last review expired.</p>
            )}
            <Button
              className="cta"
              disabled={disabled || !c.items.length || !!c.blockers.length}
              onClick={() => {
                // The review opens here, so the phone sheet stays. Only the
                // address form needs it out of the way.
                if (!profile.address?.serviceable) close();
                actions.open();
              }}
            >
              {profile.address?.serviceable
                ? "Review order"
                : "Add delivery address"}
              <span className="go" aria-hidden="true">
                <ArrowUpRight />
              </span>
            </Button>
          </>
        )}
      </footer>
    </div>
  );
}
