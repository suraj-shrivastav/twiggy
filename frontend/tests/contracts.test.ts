import { expect, it, vi } from "vitest";
import { Api } from "../src/lib/api";
import { readFileSync } from "node:fs";
import type {
  Cart,
  StreamEvent,
  WebAddInput,
} from "../src/lib/generated/contracts";
import Ajv from "ajv/dist/2020";

it("accepts canonical web snapshots and discriminated events", () => {
  const schema = JSON.parse(
    readFileSync("../backend/contracts/openapi.json", "utf8"),
  );
  const ajv = new Ajv({
    strict: false,
    verifyFormats: false,
    validateFormats: false,
  } as ConstructorParameters<typeof Ajv>[0]);
  const check = (key: string) =>
    ajv.compile({
      components: schema.components,
      $ref: "#/components/schemas/" + key,
    });
  const cart = check("Cart"),
    event = check("StreamEvent");
  const snapshot: Cart = JSON.parse(
    readFileSync("../backend/tests/commerce/fixtures/view_cart.json", "utf8"),
  );
  expect(cart(snapshot)).toBe(true);
  expect(cart({ ...snapshot, eta_minutes: null })).toBe(true);
  expect(cart({ ...snapshot, eta_minutes: undefined })).toBe(false);
  const events: StreamEvent[] = JSON.parse(
    readFileSync("../backend/tests/core/fixtures/chat_events.json", "utf8"),
  );
  for (const e of events) expect(event(e)).toBe(true);
  expect(event({ ...events[0], type: "unknown" })).toBe(false);
  const input: WebAddInput = { cart_id: "abc", dish_id: "d", quantity: 1 };
  expect(check("WebAddInput")(input)).toBe(true);
});
it("isolates sessions, sends csrf on writes and retires expired clients", async () => {
  const expired = vi.fn();
  const api = new Api(expired);
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ csrf_token: "abc" }))
    .mockResolvedValueOnce(
      Response.json(
        { error: { code: "INVALID", message: "Expired" } },
        { status: 401 },
      ),
    );
  vi.stubGlobal("fetch", fetcher);
  await api.session();
  await expect(api.request("/cart", "PUT", {})).rejects.toMatchObject({
    status: 401,
  });
  expect(fetcher.mock.calls[1][1].headers.get("X-CSRF-Token")).toBe("abc");
  expect(expired).toHaveBeenCalledOnce();
  expect(api.signal.aborted).toBe(true);
  vi.unstubAllGlobals();
});
