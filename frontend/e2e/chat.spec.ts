import { expect, test } from "playwright/test";
import { readFileSync } from "node:fs";

const data = (path: string) =>
  JSON.parse(readFileSync("../backend/tests/" + path + ".json", "utf8"));
const cart = data("commerce/fixtures/view_cart");
const events = data("core/fixtures/chat_events");
const review = events.find(
  (e: { type: string }) => e.type === "review_required",
).payload;

test("fixture chat: retry a failed turn, review and approve", async ({
  page,
}) => {
  const turns: Record<string, unknown>[] = [];
  await page.route("**/api/**", async (r) => {
    const path = new URL(r.request().url()).pathname;
    if (path === "/api/session")
      return r.fulfill({
        json: {
          authenticated: true,
          profile_complete: true,
          actor_id: "one",
          features: {},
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
    if (path === "/api/cart") return r.fulfill({ json: review.cart ?? cart });
    if (path.endsWith("/menu"))
      return r.fulfill({ json: data("commerce/fixtures/get_menu") });
    if (path !== "/api/chat/turns") return r.abort();
    const body = r.request().postDataJSON();
    turns.push(body);
    const frames = [
      [
        [
          "error",
          {
            recoverable: true,
            error: {
              code: "TEMPORARILY_UNAVAILABLE",
              message: "Genie is temporarily unavailable.",
            },
          },
        ],
        ["done", { state: "failed" }],
      ],
      [
        [
          "review_required",
          {
            ...review,
            expires_at: new Date(Date.now() + 300000).toISOString(),
          },
        ],
        ["done", { state: "completed" }],
      ],
      [
        ["text_delta", { text: "Okay, I did not place the order." }],
        ["done", { state: "completed" }],
      ],
    ][turns.length - 1];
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
  await page.goto("/");
  await page.getByLabel("Message Genie").fill("review my order");
  await page.getByLabel("Message Genie").press("Enter");
  await page.getByRole("button", { name: "Try again" }).click();
  // The review opens in the cart. On a phone the cart is a sheet behind the bar button.
  if (page.viewportSize()!.width < 700)
    await page
      .getByRole("button", { name: /^Review order · .*View cart$/ })
      .click();
  await expect(page.getByRole("region", { name: "Order review" })).toHaveCount(
    1,
  );
  await expect(
    page.getByRole("main").getByRole("region", { name: "Order review" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Decline" }).click();
  await expect(
    page.getByText("Okay, I did not place the order."),
  ).toBeVisible();
  expect(turns[2]).toMatchObject({
    action: { kind: "decline" },
    display_ref: review.display_ref,
    step: review.step,
  });
});
