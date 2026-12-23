import { useMascot } from "../application/useMascot";
import type { Scene } from "../application/signals";

// The character and its bubble arrive in the next stage. This renders the state.
export default function Dock(scene: Scene) {
  const { state } = useMascot(scene);
  return (
    <div
      className="mascot"
      data-mood={state.mood}
      data-still={state.still}
      aria-hidden="true"
    />
  );
}
