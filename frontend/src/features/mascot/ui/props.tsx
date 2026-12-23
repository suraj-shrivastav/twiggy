import type { Prop } from "../domain/food";

// What Miso holds. Each prop is its own layer over the same body; they arrive in a later stage.
export function Held({ prop }: { prop: Prop }) {
  void prop;
  return null;
}
