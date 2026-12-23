import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

it("starts a local server for a standalone browser run", async () => {
  vi.stubEnv("WEB_ORIGIN", "");
  const { default: config } = await import("../playwright.config");
  expect(config.webServer).toMatchObject({
    url: config.use?.baseURL,
    command: expect.stringContaining("npm run dev"),
  });
});

it("does not start a local server against a provided deployment", async () => {
  vi.stubEnv("WEB_ORIGIN", "https://example.invalid");
  const { default: config } = await import("../playwright.config");
  expect(config.webServer).toBeUndefined();
  expect(config.use?.baseURL).toBe("https://example.invalid");
});
