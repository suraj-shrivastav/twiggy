import { test, expect } from "playwright/test";
test("anonymous session, keyboard focus and global theme", async ({
  page,
}, info) => {
  const refused = {
    status: 401,
    json: { error: { message: "Invalid", code: "UNAUTHENTICATED" } },
  };
  await page.route("**/api/**", (r) =>
    new URL(r.request().url()).pathname === "/api/session"
      ? r.fulfill({
          json: {
            authenticated: false,
            actor_id: null,
            profile_complete: false,
            csrf_token: "nonce",
            features: {},
          },
        })
      : // The profile and the cart are asked for beside the session check.
        r.fulfill(refused),
  );
  const early = page.waitForResponse("**/api/cart");
  await page.goto("/?auth=sign_in");
  const submit = page.getByRole("button", { name: "Sign in", exact: true });
  await expect(submit).toBeVisible();
  // Nobody was signed in, so the refused reads are no expired session.
  await early;
  await expect(page.getByText(/session expired/i)).toHaveCount(0);
  await expect(submit).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Email")).toBeFocused();
  await page.screenshot({ path: info.outputPath("account.png") });
  const before = await submit.evaluate(
    (el) => getComputedStyle(el).backgroundColor,
  );
  await page.evaluate(() =>
    document.documentElement.style.setProperty("--primary", "var(--accent)"),
  );
  await expect(submit).not.toHaveCSS("background-color", before);
  await expect(page.locator(".brand")).not.toHaveCSS("color", before);
  await page.getByLabel("Email").fill("demo@example.invalid");
  await page.getByLabel("Password", { exact: true }).fill("test-password");
  await page.route("**/api/auth/login", async (r) => {
    expect(r.request().headers()["x-csrf-token"]).toBe("nonce");
    await r.fulfill(refused);
  });
  await submit.click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(
    "sign in",
  );
});
