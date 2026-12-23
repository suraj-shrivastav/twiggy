import { useEffect, useState, useSyncExternalStore } from "react";
import { Mind } from "./mind";
import type { Scene } from "./signals";

export function useMascot(scene: Scene) {
  const [mind] = useState(() => new Mind());
  const { cart, history, busy, approval, trouble, offline, order } = scene;
  useEffect(() => {
    mind.observe({ cart, history, busy, approval, trouble, offline, order });
  }, [mind, cart, history, busy, approval, trouble, offline, order]);
  useEffect(() => () => mind.close(), [mind]);
  const state = useSyncExternalStore(
    mind.subscribe,
    () => mind.state,
    () => mind.state,
  );
  return { state, toggleMute: mind.toggleMute };
}
