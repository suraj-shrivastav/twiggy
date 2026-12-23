import { expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { readEvents } from "../src/features/chat/stream";
import type { StreamEvent } from "../src/lib/generated/contracts";
const events: StreamEvent[] = JSON.parse(
  readFileSync("../backend/tests/core/fixtures/chat_events.json", "utf8"),
);
function read(list: unknown[]) {
  const bytes = new TextEncoder().encode(
    ": heartbeat\r\n\r\n" +
      list
        .map(
          (e) =>
            "id: " +
            (e as StreamEvent).seq +
            "\r\ndata: " +
            JSON.stringify(e).replace(',"payload"', ',\r\ndata: "payload"') +
            "\r\n\r\n",
        )
        .join(""),
  );
  const stream = new ReadableStream({
    start(c) {
      for (const b of bytes) c.enqueue(Uint8Array.of(b));
      c.close();
    },
  });
  const received: StreamEvent[] = [];
  return readEvents(stream, events[0].turn_id, undefined, (e) =>
    received.push(e),
  ).then(() => received);
}
it("handles fragmented UTF8, multiline data, duplicates and terminal state", async () => {
  const list = events.map((e) =>
    e.type === "text_delta" ? { ...e, payload: { text: "₹ मसाला" } } : e,
  );
  expect(await read([events[0], ...list])).toEqual(list);
});
it("rejects gaps, foreign turns, unknown types, invalid payloads and truncation", async () => {
  for (const bad of [
    [events[1]],
    [{ ...events[0], turn_id: "other" }],
    [{ ...events[0], type: "other" }, ...events.slice(1)],
    [{ ...events[0], payload: {} }, ...events.slice(1)],
    events.slice(0, -1),
  ])
    await expect(read(bad)).rejects.toThrow();
});
it("checks pending turns using GET only and never redispatches", async () => {
  const { recover } = await import("../src/features/chat/stream");
  const { Api } = await import("../src/lib/api");
  const { vi } = await import("vitest");
  const { turn_id, conversation_id } = events[0];
  const request = { turn_id, conversation_id, text: "a" };
  const state = {
    turn_id,
    conversation_id,
    state: "pending",
    recovery: "pending",
    last_seq: 0,
    cart: null,
    order: null,
    review: null,
    error: null,
  };
  const api = new Api(() => {});
  const call = vi
    .spyOn(api, "request")
    .mockResolvedValueOnce(state)
    .mockResolvedValueOnce({
      ...state,
      state: "completed",
      recovery: "resolved",
    });
  const status = await recover(api, request, api.signal);
  expect(status?.recovery).toBe("resolved");
  expect(call.mock.calls.map((c) => c[1])).toEqual(["GET", "GET"]);
});
