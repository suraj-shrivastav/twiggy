import { expect, test } from "playwright/test";
import cart from "../../backend/tests/commerce/fixtures/view_cart.json";
import profile from "../../backend/tests/commerce/fixtures/get_profile.json";
import menu from "../../backend/tests/commerce/fixtures/get_menu.json";
import history from "../../backend/tests/commerce/fixtures/list_orders.json";
import detail from "../../backend/tests/commerce/fixtures/track_order.json";
import cancelled from "../../backend/tests/commerce/fixtures/cancel_order.json";

test("order history, reload, explicit cancellation and keyboard dismissal with fixtures", async ({
  page,
}) => {
  let writes = 0;
  const order = { ...detail.order, status: "ACCEPTED", can_cancel: true };
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === "/api/session")
      return route.fulfill({
        json: {
          actor_id: "one",
          authenticated: true,
          profile_complete: true,
          features: {},
          csrf_token: "fixture",
        },
      });
    if (path === "/api/profile")
      return route.fulfill({
        json: { ...profile, address: null, revision: 1 },
      });
    if (path === "/api/cart") return route.fulfill({ json: cart });
    if (path.endsWith("/menu")) return route.fulfill({ json: menu });
    if (path === "/api/orders")
      return route.fulfill({
        json: {
          ...history,
          orders: [
            { ...history.orders[0], status: writes ? "CANCELLED" : "ACCEPTED" },
          ],
        },
      });
    if (path === "/api/orders/order-1")
      return route.fulfill({
        json: { ...detail, order: writes ? cancelled.order : order },
      });
    if (path === "/api/orders/order-1/cancel") {
      expect(request.method()).toBe("POST");
      expect(request.headers()["x-csrf-token"]).toBe("fixture");
      expect(request.postDataJSON().idempotency_key).toBeTruthy();
      writes++;
      return route.fulfill({ json: cancelled });
    }
    return route.abort();
  });
  await page.goto("/");
  const trigger = // Its name grows to "Orders 1 order arriving" once the orders are read.
    page.getByRole("button", { name: /^Orders/ });
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "Your orders" });
  await dialog.getByRole("button", { name: "View order order-1" }).click();
  await expect(page).toHaveURL(/order=order-1/);
  await page.reload();
  await dialog.getByText("Refresh status").click();
  await dialog.getByText("Cancel order", { exact: true }).click();
  await dialog.getByText("Keep order").click();
  expect(writes).toBe(0);
  await dialog.getByText("Cancel order", { exact: true }).click();
  await dialog.getByText("Confirm cancellation").click();
  await expect(
    dialog.getByRole("heading", { name: "Cancelled" }),
  ).toBeVisible();
  expect(writes).toBe(1);
  expect(await dialog.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(
    true,
  );
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(page).not.toHaveURL(/order=/);
  await trigger.click();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
});
