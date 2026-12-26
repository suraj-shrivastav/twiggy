// @vitest-environment jsdom
import { createElement } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import Page from "../src/app/page";
import Docs from "../src/app/docs/page";

const visitor = {
  authenticated: false,
  actor_id: null,
  profile_complete: false,
  features: {},
  csrf_token: "nonce",
};
function serve() {
  const kept = new Map<string, string>();
  vi.stubGlobal("sessionStorage", {
    getItem: (k: string) => kept.get(k) ?? null,
    setItem: (k: string, v: string) => kept.set(k, v),
    removeItem: (k: string) => kept.delete(k),
  });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      url === "/api/session"
        ? Response.json(visitor)
        : Response.json(
            { error: { code: "UNAUTHENTICATED", message: "no" } },
            { status: 401 },
          ),
    ),
  );
}
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  history.replaceState(null, "", "/");
});

it("shows the landing page to a visitor, before and after the session check", async () => {
  serve();
  render(createElement(Page));
  expect(screen.getByRole("heading", { level: 1 }).textContent).toContain(
    "Say what you crave",
  );
  await new Promise((r) => setTimeout(r, 20));
  expect(screen.queryByText("Welcome back")).toBeNull();
});
it("opens sign-up from a craving and keeps the phrase for the chat box", async () => {
  // jsdom has no modal dialogs.
  HTMLDialogElement.prototype.showModal ??= () => {};
  HTMLDialogElement.prototype.close ??= () => {};
  serve();
  render(createElement(Page));
  fireEvent.click(
    screen.getAllByRole("link", { name: "Something sweet under ₹300" })[0],
  );
  expect(sessionStorage.getItem("twiggy-draft")).toBe(
    "Something sweet under ₹300",
  );
  history.replaceState(null, "", "/#signup");
  fireEvent(window, new HashChangeEvent("hashchange"));
  expect(
    await screen.findByRole("heading", {
      name: "Create account",
      hidden: true,
    }),
  ).toBeTruthy();
  // The form sits over the landing page, and closing it leaves the page.
  expect(screen.getByRole("heading", { level: 1, hidden: true })).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Close"));
  expect(screen.queryByLabelText("Email")).toBeNull();
  expect(location.hash).toBe("");
});
it("documents each client and the eleven tools", () => {
  render(createElement(Docs));
  for (const client of [
    "Claude Code",
    "Claude app",
    "Codex",
    "Cursor",
    "VS Code",
    "Gemini CLI",
  ])
    expect(screen.getByRole("button", { name: client })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Codex" }));
  expect(screen.getByText(/bearer_token_env_var/)).toBeTruthy();
  expect(screen.getByText("cancel_order")).toBeTruthy();
});
