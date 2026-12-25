import { expect, test } from "playwright/test";
import { readFileSync } from "node:fs";
import { createServer, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";

const data = (path: string) =>
  JSON.parse(readFileSync("../backend/tests/" + path + ".json", "utf8"));
const events = data("core/fixtures/chat_events");
const placed = events.find((e: { type: string }) => e.type === "order_updated")
  .payload.order;
// The same order some minutes on, in another status.
const later = (status: string, minutes: number) => ({
  ...placed,
  status,
  updated_at: new Date(
    Date.parse(placed.updated_at) + minutes * 60000,
  ).toISOString(),
});

test("fixture tracking: an order's card follows the order stream and says when it is not live", async ({
  page,
}) => {
  // A fulfilled route ends at once. The order stream must stay open, so it is served here.
  // `streams` holds the ones that are open now.
  const streams: ServerResponse[] = [];
  const server = createServer((_request, response) => {
    response.writeHead(200, { "content-type": "text/event-stream" });
    response.write(": keepalive\n\n");
    streams.push(response);
    response.on("close", () => streams.splice(streams.indexOf(response), 1));
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  const push = (order: object, verified_at: string) =>
    streams
      .at(-1)!
      .write(
        "event: order_snapshot\ndata: " +
          JSON.stringify({ order, verified_at }) +
          "\n\n",
      );
  let current = placed;
  const reads: string[] = [];
  let turns = 0;
  await page.route("**/api/**", async (r) => {
    const path = new URL(r.request().url()).pathname;
    if (path === "/api/session")
      return r.fulfill({
        json: {
          authenticated: true,
          profile_complete: true,
          actor_id: "one",
          features: { tracking: true },
          csrf_token: "test",
        },
      });
    if (path === "/api/profile")
      return r.fulfill({
        json: {
          ...data("commerce/fixtures/get_profile"),
          revision: 1,
          address: null,
        },
      });
    if (path === "/api/cart")
      return r.fulfill({ json: data("commerce/fixtures/view_cart") });
    if (path.endsWith("/menu"))
      return r.fulfill({ json: data("commerce/fixtures/get_menu") });
    // The list has no order, so a navbar mark can only come from the stream.
    if (path === "/api/orders")
      return r.fulfill({ json: { orders: [], next_cursor: null } });
    if (path === "/api/orders/" + placed.order_id) {
      reads.push(path);
      return r.fulfill({ json: { order: current, events: [] } });
    }
    if (path !== "/api/chat/turns") return r.abort();
    const body = r.request().postDataJSON();
    const frames = [
      [
        ["order_updated", { order: placed }],
        ["done", { state: "completed" }],
      ],
      [
        ["text_delta", { text: "It is on its way." }],
        ["done", { state: "completed" }],
      ],
    ][turns++];
    return r.fulfill({
      contentType: "text/event-stream",
      body: frames
        .map(
          ([type, payload], i) =>
            "id: " +
            (i + 1) +
            "\ndata: " +
            JSON.stringify({
              turn_id: body.turn_id,
              conversation_id: events[0].conversation_id,
              seq: i + 1,
              type,
              payload,
            }) +
            "\n\n",
        )
        .join(""),
    });
  });
  const { port } = server.address() as AddressInfo;
  await page.route("**/api/orders/events", (r) =>
    r.continue({ url: "http://127.0.0.1:" + port + "/" }),
  );
  try {
    await page.goto("/");
    await expect.poll(() => streams.length).toBe(1);
    const say = async (text: string) => {
      await page.getByLabel("Message Genie").fill(text);
      await page.getByLabel("Message Genie").press("Enter");
    };
    await say("order it");
    const card = page.locator(".receipt");
    await expect(
      card.getByRole("heading", { name: "Order placed" }),
    ).toBeVisible();
    const arriving = page.getByRole("status", { name: "1 order arriving" });

    // The stream moves the card, with no reload and no read of the order.
    push(later("ACCEPTED", 3), "2026-12-22T12:20:00Z");
    await expect(card.getByRole("heading", { name: "Accepted" })).toBeVisible();
    await expect(card.getByText("Checked 5:50 pm")).toBeVisible();
    await expect(arriving).toHaveCount(1);

    // Also after a further message, on the same card.
    await say("where is it?");
    await expect(page.getByText("It is on its way.")).toBeVisible();
    push(later("PREPARING", 5), "2026-12-22T12:25:00Z");
    await expect(
      card.getByRole("heading", { name: "Preparing" }),
    ).toBeVisible();
    await expect(card.getByText("Checked 5:55 pm")).toBeVisible();
    await expect(card).toHaveCount(1);
    expect(reads).toHaveLength(0);

    // The stream drops: the card says so, and the order is read instead.
    current = later("OUT_FOR_DELIVERY", 9);
    streams.at(-1)!.destroy();
    await expect(card.getByText(/^Not live · checked \d/)).toBeVisible();
    await expect(
      card.getByRole("heading", { name: "Out for delivery" }),
    ).toBeVisible();
    expect(reads.length).toBeGreaterThan(0);

    // The page opens the stream again by itself. The mark goes, and the card is live.
    await expect.poll(() => streams.length, { timeout: 10000 }).toBe(1);
    push(later("DELIVERED", 14), "2026-12-22T12:40:00Z");
    await expect(
      card.getByRole("heading", { name: "Delivered" }),
    ).toBeVisible();
    await expect(card.getByText("Checked 6:10 pm")).toBeVisible();
    await expect(card.getByText(/Not live/)).toHaveCount(0);
    await expect(arriving).toHaveCount(0);
    await expect(card).toHaveCount(1);
    expect(
      await page.evaluate(
        () =>
          document.documentElement.scrollWidth <=
          document.documentElement.clientWidth,
      ),
    ).toBe(true);
  } finally {
    server.closeAllConnections();
    server.close();
  }
});
