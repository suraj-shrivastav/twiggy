// The mascot's only door. Nothing outside this folder imports anything else from it.
// With the flag off this file renders nothing and loads none of the mascot's code.
import { Component, Suspense, createElement, lazy } from "react";
import type { ReactNode } from "react";
import type { Order } from "@/lib/generated/contracts";
import type { OrderStatus, Scene } from "./application/signals";
import type { Mood } from "./domain/mascot";

// Set at build time. This is the one place it is read.
const flag = process.env.NEXT_PUBLIC_FEATURE_MASCOT;
export const mascotEnabled = flag === "1" || flag === "true";

const Dock = lazy(() => import("./ui/Dock"));

// A broken mascot disappears. Ordering carries on without it.
class Boundary extends Component<{ children: ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() {
    return { broken: true };
  }
  render() {
    return this.state.broken ? null : this.props.children;
  }
}

export function MascotDock(scene: Scene) {
  if (!mascotEnabled) return null;
  return createElement(
    Boundary,
    null,
    createElement(Suspense, { fallback: null }, createElement(Dock, scene)),
  );
}

const Figure = lazy(() =>
  import("./ui/Miso").then((m) => ({ default: m.Miso })),
);
// A still Miso for the public pages. It is part of their artwork, so the dock's flag
// does not hide it.
export function MisoPortrait({ mood }: { mood: Mood }) {
  return createElement(
    Boundary,
    null,
    createElement(
      Suspense,
      { fallback: null },
      createElement(Figure, { mood }),
    ),
  );
}

// The door loads the mascot's code only when the flag is on.
const tell = (act: (m: typeof import("./application/mind")) => void) => {
  if (mascotEnabled) import("./application/mind").then(act).catch(() => {});
};
// For the part of the app that reads orders: pass on a status it already has.
export function reportOrder(order: Order) {
  tell((m) => m.orderSeen(order));
}
export function reportOrders(orders: OrderStatus[]) {
  tell((m) => m.ordersListed(orders));
}
export function reportTyping() {
  tell((m) => m.typingSeen());
}
