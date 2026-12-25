import { expect, test } from "playwright/test";
import { readFileSync } from "node:fs";
const data = (name: string) =>
  JSON.parse(
    readFileSync(
      "../backend/tests/commerce/fixtures/" + name + ".json",
      "utf8",
    ),
  );
test("signed-in fixture, cart conflict, keyboard drawer and account switch", async ({
  page,
}, info) => {
  let version = 1;
  let signedIn = true;
  await page.route("**/api/**", async (r) => {
    const path = new URL(r.request().url()).pathname;
    if (path === "/api/session")
      return r.fulfill({
        json: {
          authenticated: signedIn,
          profile_complete: signedIn,
          actor_id: signedIn ? "one" : null,
          features: {},
          csrf_token: "test",
        },
      });
    if (path === "/api/profile")
      return r.fulfill({
        json: { ...data("get_profile"), revision: 1, address: null },
      });
    if (path === "/api/cart/items") {
      const h = r.request().headers();
      expect(h["if-match"]).toBe('"1"');
      expect(h["idempotency-key"]).toBeTruthy();
      expect(h["x-csrf-token"]).toBe("test");
      expect(r.request().postDataJSON().cart_id).toBe("cart-1");
      version++;
      return r.fulfill({ status: 412, json: data("error_cart_conflict") });
    }
    if (path === "/api/cart")
      return r.fulfill({
        json: { ...data("view_cart"), cart_version: version },
      });
    if (path === "/api/restaurants")
      return r.fulfill({ json: data("search_restaurants") });
    if (path.endsWith("/menu")) return r.fulfill({ json: data("get_menu") });
    if (path === "/api/auth/logout") {
      signedIn = false;
      return r.fulfill({ json: {} });
    }
    return r.abort();
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Menus" }).click();
  await page.getByText("Find dishes").click();
  await expect(page.getByText("Sample Kitchen").first()).toBeVisible();
  await page.screenshot({ path: info.outputPath("catalogue.png") });
  await page.keyboard.press("Escape");
  if (info.project.name === "mobile") {
    const trigger = page.getByRole("button", { name: /View cart/ });
    await trigger.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(trigger).toBeFocused();
  }
  await page.getByRole("button", { name: "Menus" }).click();
  await page.getByText("Find dishes").click();
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.locator("[role=alert]:visible").first()).toContainText(
    "cart changed",
  );
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: /Profile,/ }).click();
  await page.getByText("Sign out").click();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByText("Sample Dosa")).toHaveCount(0);
});

test("fixture cart: a write that is still running adds no waiting line", async ({
  page,
}) => {
  let answer = () => {};
  const held = new Promise<void>((done) => (answer = done));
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
        json: { ...data("get_profile"), revision: 1, address: null },
      });
    if (path === "/api/cart/items") {
      await held;
      return r.fulfill({ json: { ...data("view_cart"), cart_version: 2 } });
    }
    if (path === "/api/cart")
      return r.fulfill({ json: { ...data("view_cart"), cart_version: 1 } });
    if (path === "/api/restaurants")
      return r.fulfill({ json: data("search_restaurants") });
    if (path.endsWith("/menu")) return r.fulfill({ json: data("get_menu") });
    return r.abort();
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Menus" }).click();
  await page.getByText("Find dishes").click();
  const add = page.getByRole("button", { name: "Add", exact: true });
  await add.click();
  // The write is running: its button is off, and nothing else is said about it.
  await expect(add).toBeDisabled();
  await expect(page.getByText("Checking your cart…")).toHaveCount(0);
  answer();
  await expect(
    page.locator("[role=status]:visible", { hasText: "Cart updated." }),
  ).toBeVisible();
});
