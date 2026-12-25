import { expect, it, vi } from "vitest";
import { paise, inr } from "../src/lib/money";
import { Api } from "../src/lib/api";
it("parses exact decimal INR without rounding user input", () => {
  expect(paise("2000.01")).toBe(200001);
  expect(paise("0.7")).toBe(70);
  expect(inr(29999)).toBe("₹299.99");
  for (const value of ["", "-4", "0.001", "30abc", "1e2", "10000000001"])
    expect(paise(value)).toBeNull();
});
it("rejects late results even if fetch ignores abort", async () => {
  const client = new Api(vi.fn());
  vi.stubGlobal("fetch", async () => Response.json({ actor_id: "old" }));
  const call = client.session();
  client.close();
  await expect(call).rejects.toMatchObject({ name: "AbortError" });
  vi.unstubAllGlobals();
});
it("fails an early read alone on a 401, and signs out on any later one", async () => {
  const expired = vi.fn();
  const client = new Api(expired);
  const refused = () =>
    Response.json(
      { error: { code: "UNAUTHENTICATED", message: "Sign in to continue." } },
      { status: 401 },
    );
  vi.stubGlobal("fetch", async () => refused());
  await expect(client.early("/profile")).rejects.toMatchObject({ status: 401 });
  expect(expired).not.toHaveBeenCalled();
  expect(client.signal.aborted).toBe(false);
  await expect(client.request("/profile")).rejects.toMatchObject({
    status: 401,
  });
  expect(expired).toHaveBeenCalledOnce();
  expect(client.signal.aborted).toBe(true);
  vi.unstubAllGlobals();
});
