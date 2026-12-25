import { useMascot } from "../application/useMascot";
import type { Scene } from "../application/signals";
import { Miso } from "./Miso";

// Miso stands on the composer. Miso and its thought bubble are decoration,
// hidden from assistive technology. Pointing at Miso gets a cheeky thought.
export default function Dock(scene: Scene) {
  const { state, poke } = useMascot(scene);
  return (
    <div className="mascot" data-mood={state.mood} data-still={state.still}>
      {state.line && (
        <p className="mascot-bubble" aria-hidden="true">
          {state.line}
        </p>
      )}
      <span className="mascot-figure" onPointerEnter={poke}>
        <Miso mood={state.mood} prop={state.prop} />
      </span>
    </div>
  );
}
