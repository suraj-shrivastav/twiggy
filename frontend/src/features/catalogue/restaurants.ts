import { useEffect, useReducer } from "react";
import type { Api } from "@/lib/api";
import type { GetMenuResult, Restaurant } from "@/lib/generated/contracts";
import { keep, recall } from "@/lib/keep";

const key = (id: string) => "restaurant:" + id;
// Search results and Genie's cards name their restaurants. Each one is kept for the
// session, because the cart names its restaurant only by ID.
export function note(api: Api, r: Restaurant) {
  keep(api, key(r.restaurant_id), r.name);
}
// The name of the cart's restaurant. Its menu is asked for only when nothing shown in
// this session has named it.
export function useRestaurantName(api: Api, id?: string | null) {
  // A kept name is read while drawing, so one that arrives later needs a new drawing.
  const [, redraw] = useReducer((n: number) => n + 1, 0);
  const name = id ? recall<string>(api, key(id)) : undefined;
  useEffect(() => {
    if (!id || name) return;
    let live = true;
    api
      .request<GetMenuResult>(
        "/restaurants/" + encodeURIComponent(id) + "/menu?limit=1",
      )
      .then((data) => {
        note(api, data.restaurant);
        if (live) redraw();
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [api, id, name]);
  return name;
}
