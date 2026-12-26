import { expect, test } from "playwright/test";
import { readFileSync } from "node:fs";

const data = (path: string) =>
  JSON.parse(readFileSync("../backend/tests/" + path + ".json", "utf8"));

test("background art shows in both themes and recedes once the chat starts", async ({
  page,
}) => {
  await page.route("**/api/**", (r) => {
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
    if (path === "/api/cart")
      return r.fulfill({ json: data("commerce/fixtures/view_cart") });
    return r.abort();
  });
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const art = page.locator(".art-stage");
  const stroke = () => art.evaluate((e) => getComputedStyle(e).stroke);
  const ink = () =>
    page.locator("body").evaluate((e) => getComputedStyle(e).color);

  // The lines take the theme's text colour, so they stand out on its paper.
  await expect(art).toBeVisible();
  expect(await stroke()).toBe(await ink());
  await page.getByRole("button", { name: "Dark mode" }).click();
  expect(await stroke()).toBe(await ink());

  await expect(art).toHaveCSS("filter", "none");
  await page.getByRole("textbox").fill("something spicy");
  await page.keyboard.press("Enter");
  await expect(art).toHaveCSS("filter", "blur(2px)");
  await expect(art).toHaveCSS("opacity", "0.12");
});
