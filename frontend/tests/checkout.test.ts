// @vitest-environment jsdom
import { act, renderHook } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { useCheckout } from "../src/features/checkout/useCheckout";
import {
  activeReview,
  turn,
  validOffer,
} from "../src/features/checkout/approval";
const events = JSON.parse(
  readFileSync("../backend/tests/core/fixtures/chat_events.json", "utf8"),
);
const review = events[6].payload,
  offer = events[5].payload;
const at = Date.parse(review.expires_at) - 100;
it("requires displayed, unexpired matching snapshot and correct high-value boundary", () => {
  const c = review.cart;
  expect(activeReview(review, c, at)).toBe(true);
  expect(activeReview(review, c, at + 100)).toBe(false);
  expect(activeReview(review, { ...c, fees_paise: 99 }, at)).toBe(false);
  for (const total of [200000, 200001]) {
    const cart = {
      ...c,
      total_paise: total,
      max_total_paise: 300000,
      subtotal_paise: total,
      items: [
        { ...c.items[0], unit_price_paise: total, line_total_paise: total },
      ],
    };
    expect(
      activeReview({ ...review, cart, step: "high_value" }, cart, at),
    ).toBe(total > 200000);
  }
});
it("keeps text as text and binds one visible step per turn", () => {
  const id = events[0].conversation_id;
  expect(turn(id, "yes, but make it two", review)).toMatchObject({
    text: "yes, but make it two",
    display_ref: review.display_ref,
    step: review.step,
  });
  expect(turn(id, "yes")).not.toHaveProperty("display_ref");
  expect(() => turn(id, { kind: "approve" })).toThrow();
  expect(turn(id, { kind: "approve" }, review).turn_id).not.toBe(
    turn(id, { kind: "approve" }, review).turn_id,
  );
});
it("rejects stale replacement offers", () => {
  expect(validOffer(offer, review.cart, at)).toBe(true);
  expect(validOffer(offer, { ...review.cart, cart_version: 999 }, at)).toBe(
    false,
  );
});

it("reads a spoken Hindi yes beside a review as approval", async () => {
  const { approves } = await import("../src/features/checkout/approval");
  const beside = { turn_id: "t", display_ref: "d", step: "review" as const };
  for (const text of ["हाँ", "हां जी।", "हाँ कर दो", "कन्फर्म"])
    expect(approves({ ...beside, text })).toBe(true);
  for (const text of ["नहीं", "हाँ और एक डोसा"])
    expect(approves({ ...beside, text })).toBe(false);
  expect(approves({ turn_id: "t", text: "हाँ" })).toBe(false);
});
it("keeps its state when the same review is reported twice", () => {
  const { result } = renderHook(() => useCheckout());
  const off = result.current.state;
  expect(off).toEqual({
    review: undefined,
    previous: undefined,
    updating: false,
    expired: false,
    busy: false,
  });
  const next = { review, updating: false, expired: false, busy: true };
  act(() => result.current.report(next));
  const first = result.current.state;
  expect(first).toEqual(next);
  act(() => result.current.report({ ...next, review: { ...review } }));
  expect(result.current.state).toBe(first);
  for (const change of [
    { updating: true },
    { expired: true },
    { busy: false },
    { review: undefined },
    { review: { ...review, display_ref: "another" } },
    { review: { ...review, expires_at: "2030-01-01T00:00:00Z" } },
    { previous: review },
  ]) {
    act(() => result.current.report({ ...next, ...change }));
    expect(result.current.state).toEqual({ ...next, ...change });
    act(() => result.current.report(next));
  }
});
it("passes each action to the control and does nothing without one", () => {
  const { result, rerender } = renderHook(() => useCheckout());
  const { actions } = result.current;
  expect(() => {
    actions.open();
    actions.approve();
    actions.decline();
    actions.schedule(null);
  }).not.toThrow();
  const control = {
    open: vi.fn(),
    approve: vi.fn(),
    decline: vi.fn(),
    schedule: vi.fn(),
  };
  result.current.control.current = control;
  rerender();
  expect(result.current.actions).toBe(actions);
  actions.open();
  actions.approve();
  actions.decline();
  actions.schedule("2026-12-26T14:30:00Z");
  expect(control.open).toHaveBeenCalledOnce();
  expect(control.approve).toHaveBeenCalledOnce();
  expect(control.decline).toHaveBeenCalledOnce();
  expect(control.schedule).toHaveBeenCalledWith("2026-12-26T14:30:00Z");
});
