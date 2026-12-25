import { act } from "@testing-library/react";
import { vi } from "vitest";
import type { Order } from "../src/lib/generated/contracts";

// Stands in for the browser's EventSource. The test plays the server.
export class Source {
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;
  private heard = new Map<string, (e: { data: string }) => void>();
  constructor(readonly url: string) {
    opened.push(this);
  }
  addEventListener(type: string, listener: (e: { data: string }) => void) {
    this.heard.set(type, listener);
  }
  close() {
    this.closed = true;
  }
  open() {
    act(() => this.onopen?.());
  }
  send(order: Order, verified_at: string) {
    const data = JSON.stringify({ order, verified_at });
    act(() => this.heard.get("order_snapshot")?.({ data }));
  }
  fail() {
    act(() => this.onerror?.());
  }
}
let opened: Source[] = [];
// Every stream the page opens from here on, oldest first.
export function streams() {
  opened = [];
  vi.stubGlobal("EventSource", Source);
  return opened;
}
