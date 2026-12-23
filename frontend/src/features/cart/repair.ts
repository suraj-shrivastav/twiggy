import { useEffect, useState } from "react";
import type { Api } from "@/lib/api";
import type {
  Cart,
  GetMenuResult,
  ProfileView,
} from "@/lib/generated/contracts";

// The cart only has aggregate blockers. Attribute a line only from an exact menu ID.
export function useRepairMenu(api: Api, cart: Cart, profile: ProfileView) {
  const [result, setResult] = useState<{ cart: Cart; menu?: GetMenuResult }>();
  useEffect(() => {
    const id = cart.restaurant_id;
    if (
      !id ||
      !cart.blockers.some((code) =>
        ["DIET_BLOCKED", "ALLERGEN_BLOCKED", "DISH_UNAVAILABLE"].includes(code),
      )
    )
      return;
    let active = true;
    async function check(restaurantId: string) {
      const params = new URLSearchParams({
        limit: "50",
        diet: cart.constraints.diet ?? profile.diet,
      });
      for (const item of new Set([
        ...profile.allergens,
        ...(cart.constraints.excluded_allergens ?? []),
      ])) {
        params.append("excluded_allergens", item);
      }
      const dishes: GetMenuResult["dishes"] = [];
      const seen = new Set<string>();
      while (active) {
        const page = await api.request<GetMenuResult>(
          "/restaurants/" +
            encodeURIComponent(restaurantId) +
            "/menu?" +
            params,
        );
        if (!active) return;
        if (
          page.restaurant.restaurant_id !== restaurantId ||
          page.restaurant.city !== profile.city
        )
          break;
        dishes.push(...page.dishes);
        if (!page.next_cursor) {
          setResult({ cart, menu: { ...page, dishes } });
          return;
        }
        if (seen.has(page.next_cursor)) break;
        seen.add(page.next_cursor);
        params.set("cursor", page.next_cursor);
      }
      if (active) setResult({ cart });
    }
    void check(id).catch(() => {
      if (active) setResult({ cart });
    });
    return () => {
      active = false;
    };
  }, [api, cart, profile]);
  return result?.cart === cart ? result : undefined;
}
