import { useState, useRef, useEffect } from "react";
import { Info, Plus, Search, TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Api, message } from "@/lib/api";
import type {
  Cart,
  ProfileView,
  Restaurant,
  Dish,
  SearchRestaurantsResult,
  GetMenuResult,
} from "@/lib/generated/contracts";
import { inr, paise } from "@/lib/money";
import { canChoose } from "../cart/state";
const vegLabels = { veg: "Veg", egg: "Egg", nonveg: "Non-veg" };
type Props = {
  cart: Cart;
  disabled: boolean;
  choose: (r: Restaurant, d: Dish) => void;
  outgoing?: Cart["items"][number];
};
// Why a dish cannot be chosen, in the person's terms.
function blocked(
  cart: Cart,
  restaurant: Restaurant,
  dish: Dish,
  outgoing: Props["outgoing"],
  replace: boolean,
) {
  if (dish.dish_id === outgoing?.dish_id) return "In your cart now";
  if (dish.availability === "UNAVAILABLE") return "Unavailable";
  if (!restaurant.is_open) return "Restaurant closed";
  const {
    diet,
    excluded_allergens: excluded,
    max_eta_minutes: eta,
  } = cart.constraints;
  const avoided = dish.allergens?.filter((a) => excluded?.includes(a)) ?? [];
  if (avoided.length)
    return "You avoid " + avoided.join(", ").replaceAll("_", " ");
  if (dish.availability === "RESTRICTED")
    return diet && diet !== "nonveg" && dish.veg_type === "nonveg"
      ? "Not vegetarian"
      : "Outside your diet or allergens";
  if (eta != null && dish.eta_minutes != null && dish.eta_minutes > eta)
    return "Over your " + eta + " min limit";
  const cost =
    (replace ? 0 : cart.total_paise - (outgoing?.line_total_paise ?? 0)) +
    dish.price_paise * (outgoing?.quantity ?? 1);
  if (cost > cart.max_total_paise)
    return "Over your " + inr(cart.max_total_paise) + " order limit";
  return "Check cart requirements";
}
export function DishCard({
  restaurant: r,
  dish: d,
  cart,
  disabled,
  choose,
  outgoing,
}: Props & { restaurant: Restaurant; dish: Dish }) {
  const replace =
    !!cart.restaurant_id && cart.restaurant_id !== r.restaurant_id;
  const allowed =
    r.is_open &&
    canChoose(cart, d, outgoing, replace) &&
    (!outgoing || (!replace && d.dish_id !== outgoing.dish_id));
  const [details, setDetails] = useState(false);
  // A mouse reads the details by hovering; touch and keys press the button.
  const hovering = useRef(false);
  const allergens =
    d.allergens === null
      ? "Allergens unknown"
      : d.allergens.length
        ? "Contains " + d.allergens.join(", ").replaceAll("_", " ")
        : "No listed allergens";
  return (
    <article
      className="dish"
      onKeyDown={(e) => {
        if (e.key !== "Escape" || !details) return;
        // Closes the details only, not the dialog they may be in.
        e.preventDefault();
        setDetails(false);
      }}
    >
      <div className="row dish-head">
        <h3>{d.name}</h3>
        <Button
          variant="ghost"
          aria-label={"Details for " + d.name}
          aria-expanded={details}
          onPointerEnter={(e) => {
            if (e.pointerType !== "mouse") return;
            hovering.current = true;
            setDetails(true);
          }}
          onPointerLeave={(e) => {
            if (e.pointerType !== "mouse") return;
            hovering.current = false;
            setDetails(false);
          }}
          onClick={() => setDetails(hovering.current || !details)}
          onBlur={() => setDetails(false)}
        >
          <Info />
        </Button>
      </div>
      <ul className="facts">
        <li>
          <i
            className="mark"
            data-diet={d.veg_type ?? "unknown"}
            aria-hidden="true"
          />
          {d.veg_type ? vegLabels[d.veg_type] : "Diet unknown"}
        </li>
        <li>
          {d.spice_level == null ? (
            "Spice unknown"
          ) : (
            <>
              Spice
              <span className="heat" aria-hidden="true">
                {[1, 2, 3, 4, 5].map((n) => (
                  <i key={n} data-on={n <= d.spice_level!} />
                ))}
              </span>
              <span className="sr-only">{d.spice_level}/5</span>
            </>
          )}
        </li>
        <li>
          {d.eta_minutes == null ? "ETA unavailable" : d.eta_minutes + " min"}
        </li>
        {/* A known or unknown allergen risk is never hidden behind the button. */}
        {(d.allergens === null || d.allergens.length > 0) && (
          <li className="caution">
            <TriangleAlert />
            {allergens}
          </li>
        )}
      </ul>
      {/* The details float over the card, so no card changes size. */}
      <div className="about">
        {details && (
          <dl className="details">
            <dt>Allergens</dt>
            <dd>{allergens}</dd>
            <dt>Estimated time</dt>
            <dd>
              {d.eta_minutes == null
                ? "Unavailable"
                : d.eta_minutes + " min estimate"}
            </dd>
            <dt>Preparation</dt>
            <dd>
              {d.prep_minutes == null ? "Unknown" : d.prep_minutes + " min"}
            </dd>
            <dt>Jain friendly</dt>
            <dd>
              {d.jain_friendly == null
                ? "Unknown"
                : d.jain_friendly
                  ? "Yes"
                  : "No"}
            </dd>
          </dl>
        )}
      </div>
      <div className="row dish-foot">
        <strong className="price">{inr(d.price_paise)}</strong>
        {allowed ? (
          <Button
            disabled={disabled}
            variant="outline"
            onClick={() => choose(r, d)}
          >
            {!outgoing && !replace && <Plus />}
            <span>
              {outgoing
                ? "Preview swap"
                : replace
                  ? "Change restaurant"
                  : "Add"}
            </span>
          </Button>
        ) : (
          <small>{blocked(cart, r, d, outgoing, replace)}</small>
        )}
      </div>
    </article>
  );
}
export function Results({
  api,
  profile,
  ...props
}: Props & { api: Api; profile: ProfileView }) {
  const [result, setResult] = useState<SearchRestaurantsResult>(),
    [loading, setLoading] = useState(false),
    [error, setError] = useState("");
  const [menu, setMenu] = useState<GetMenuResult>();
  const seq = useRef(0);
  const { cart, outgoing } = props;
  function filters() {
    const params = new URLSearchParams({
      city: profile.city,
      limit: "50",
      diet: cart.constraints.diet ?? profile.diet,
    });
    for (const a of new Set([
      ...profile.allergens,
      ...(cart.constraints.excluded_allergens ?? []),
    ]))
      params.append("excluded_allergens", a);
    if (cart.constraints.max_eta_minutes != null)
      params.set("max_eta_minutes", String(cart.constraints.max_eta_minutes));
    return params;
  }
  async function open(id: string) {
    const n = ++seq.current;
    setLoading(true);
    setError("");
    setMenu(undefined);
    try {
      const next = await api.request<GetMenuResult>(
        "/restaurants/" + encodeURIComponent(id) + "/menu?" + filters(),
      );
      if (n === seq.current) setMenu(next);
    } catch (e) {
      if (n === seq.current) setError(message(e));
    } finally {
      if (n === seq.current) setLoading(false);
    }
  }
  async function search(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget),
      params = filters();
    const price = String(form.get("price"));
    if (price && paise(price) === null) {
      setError("Check the per-dish price.");
      return;
    }
    if (price) params.set("max_price_paise", String(paise(price)));
    for (const field of ["dish_name", "cuisine"]) {
      const said = String(form.get(field)).trim();
      if (said) params.set(field, said);
    }
    if (form.has("spicy")) params.set("min_spice_level", "4");
    const n = ++seq.current;
    setLoading(true);
    setError("");
    setMenu(undefined);
    setResult(undefined);
    try {
      const data = await api.request<SearchRestaurantsResult>(
        "/restaurants?" + params,
      );
      if (n === seq.current) setResult(data);
    } catch (e) {
      if (n === seq.current) setError(message(e));
    } finally {
      if (n === seq.current) setLoading(false);
    }
  }
  useEffect(() => {
    const active = seq;
    return () => {
      active.current++;
    };
  }, []);
  return (
    <section className="stack">
      {outgoing ? (
        <>
          <div className="toolbar">
            <h2>Replace {outgoing.name}</h2>
            <Button
              variant="outline"
              disabled={loading}
              onClick={() => open(cart.restaurant_id!)}
            >
              See this restaurant’s menu
            </Button>
          </div>
        </>
      ) : (
        <>
          <h2>Explore menus in {profile.city}</h2>
          <form onSubmit={search}>
            <div className="fields">
              <label>
                Dish
                <input name="dish_name" placeholder="Any dish" />
              </label>
              <label>
                Cuisine
                <input name="cuisine" placeholder="Any cuisine" />
              </label>
              <label>
                Per dish, up to ₹
                <input
                  name="price"
                  inputMode="decimal"
                  placeholder="Any price"
                />
              </label>
            </div>
            <div className="row">
              <label className="check">
                <input type="checkbox" name="spicy" />
                Spicy · 4–5
              </label>
              <Button type="submit" disabled={loading || props.disabled}>
                <Search />
                Find dishes
              </Button>
            </div>
          </form>
        </>
      )}
      {loading && <p role="status">Checking menus…</p>}
      {error && <p role="alert">{error}</p>}
      {menu && !outgoing && (
        <Button variant="ghost" onClick={() => setMenu(undefined)}>
          Back to matches
        </Button>
      )}
      {!loading &&
        !error &&
        (menu
          ? menu.dishes.length === 0
          : result?.restaurants.length === 0) && (
          <p role="status">No matches. Try another filter.</p>
        )}
      {(menu
        ? [{ restaurant: menu.restaurant, matching_dishes: menu.dishes }]
        : result?.restaurants
      )?.map(({ restaurant: r, matching_dishes }) => (
        <section key={r.restaurant_id} className="restaurant">
          <div className="row">
            <h2>{r.name}</h2>
            <span>
              {r.rating} ★ · {r.is_open ? r.cuisine : "Closed"}
            </span>
          </div>
          <div className="dishes">
            {matching_dishes.map((d) => (
              <DishCard key={d.dish_id} restaurant={r} dish={d} {...props} />
            ))}
          </div>
          {!menu && (
            <Button
              disabled={loading}
              variant="ghost"
              onClick={() => open(r.restaurant_id)}
            >
              Full menu →
            </Button>
          )}
        </section>
      ))}
      {(menu ? menu.next_cursor : result?.next_cursor) && (
        <p>Partial results. Narrow your search to see more.</p>
      )}
    </section>
  );
}
