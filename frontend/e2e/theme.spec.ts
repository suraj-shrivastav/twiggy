import { test, expect } from "playwright/test";

test("starts as the device says and keeps the person's choice", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.route("**/api/**", (r) =>
    r.fulfill({
      json: {
        authenticated: false,
        actor_id: null,
        profile_complete: false,
        csrf_token: "nonce",
        features: {},
      },
    }),
  );
  await page.goto("/");
  const html = page.locator("html");
  await expect(html).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Dark mode" }).click();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(page.getByRole("button", { name: "Light mode" })).toBeVisible();
});
