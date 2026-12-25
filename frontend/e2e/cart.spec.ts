import { expect, test, type Page } from "playwright/test";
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

// A signed-in account with the fixture cart, whose cart writes wait for `answer`.
async function heldWrite(
  page: Page,
  reply: { status?: number; json: unknown },
) {
  let answer = () => {};
  const held = new Promise<void>((done) => (answer = done));
  const writes: unknown[] = [];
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
    if (path === "/api/cart" && r.request().method() === "PUT") {
      writes.push(r.request().postDataJSON());
      await held;
      return r.fulfill(reply);
    }
    if (path === "/api/cart") return r.fulfill({ json: data("view_cart") });
    if (path.endsWith("/menu")) return r.fulfill({ json: data("get_menu") });
    return r.abort();
  });
  return { answer, writes };
}
// The cart panel: beside the chat on a wide screen, in a sheet on a phone.
async function openCart(page: Page, mobile: boolean) {
  await page.goto("/");
  if (mobile) await page.getByRole("button", { name: /View cart/ }).click();
  const panel = page.locator(".cart");
  await expect(panel.locator(".stepper")).toHaveText("2");
  return panel;
}

test("fixture cart: a quantity change shows before the server answers, then the server's cart", async ({
  page,
}, info) => {
  const cart = data("view_cart");
  // The server prices the same change with a fee the page could not know.
  const { answer, writes } = await heldWrite(page, {
    json: {
      ...cart,
      cart_version: 2,
      items: [{ ...cart.items[0], quantity: 3, line_total_paise: 54000 }],
      subtotal_paise: 54000,
      fees_paise: 5000,
      total_paise: 59000,
    },
  });
  const panel = await openCart(page, info.project.name === "mobile");
  await panel.getByRole("button", { name: "Increase Sample Dosa" }).click();
  // The write is running: the new quantity is drawn from the cart's own unit price.
  await expect(panel.locator(".stepper")).toHaveText("3");
  await expect(panel.locator(".line b")).toHaveText("₹540");
  await expect(panel.locator(".total")).toHaveText("₹580");
  for (const name of ["Decrease", "Increase", "Remove", "Swap"])
    await expect(
      panel.getByRole("button", { name: name + " Sample Dosa" }),
    ).toBeDisabled();
  expect(writes).toEqual([
    {
      cart_id: "cart-1",
      expected_cart_version: 1,
      idempotency_key: expect.any(String),
      items: [{ dish_id: "D0001", quantity: 3 }],
    },
  ]);
  answer();
  await expect(panel.locator(".total")).toHaveText("₹590");
  await expect(panel.locator(".stepper")).toHaveText("3");
  await expect(
    panel.getByRole("button", { name: "Decrease Sample Dosa" }),
  ).toBeEnabled();
  expect(writes).toHaveLength(1);
});

test("fixture cart: a refused removal brings the line back with the reason", async ({
  page,
}, info) => {
  const { answer } = await heldWrite(page, {
    status: 412,
    json: data("error_cart_conflict"),
  });
  const panel = await openCart(page, info.project.name === "mobile");
  await panel.getByRole("button", { name: "Remove Sample Dosa" }).click();
  // The write is running: the line is gone.
  await expect(panel.getByText("Sample Dosa")).toHaveCount(0);
  await expect(panel.getByText("Your cart is empty.")).toBeVisible();
  answer();
  await expect(panel.locator(".stepper")).toHaveText("2");
  await expect(panel.locator(".line b")).toHaveText("₹360");
  await expect(panel.locator(".total")).toHaveText("₹400");
  await expect(page.locator("[role=alert]:visible").first()).toContainText(
    "cart changed",
  );
  await expect(
    panel.getByRole("button", { name: "Remove Sample Dosa" }),
  ).toBeEnabled();
});
