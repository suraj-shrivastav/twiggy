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
