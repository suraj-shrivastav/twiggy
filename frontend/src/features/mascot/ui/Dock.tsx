import { MessageCircle, MessageCircleOff } from "lucide-react";
import { useMascot } from "../application/useMascot";
import type { Scene } from "../application/signals";
import { Miso } from "./Miso";

// Miso stands on the composer. The bubble is decoration and hidden from
// assistive technology. Miso itself is the mute control.
export default function Dock(scene: Scene) {
  const { state, toggleMute } = useMascot(scene);
  return (
    <div
      className="mascot"
      data-mood={state.mood}
      data-still={state.still}
      data-welcome={!scene.history.length}
    >
      {state.line && (
        <p className="mascot-bubble" aria-hidden="true">
          {state.line}
        </p>
      )}
      <button
        type="button"
        className="mascot-figure"
        aria-pressed={state.muted}
        aria-label="Mute Miso"
        title={state.muted ? "Miso is muted" : "Mute Miso"}
        onClick={toggleMute}
      >
        <Miso mood={state.mood} prop={state.prop} />
        <span className="mascot-badge">
          {state.muted ? <MessageCircleOff /> : <MessageCircle />}
        </span>
      </button>
    </div>
  );
}
