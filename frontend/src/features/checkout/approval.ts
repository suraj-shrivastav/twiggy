import type {
  Cart,
  TurnRequest,
  ReviewRequired,
  ReplacementRequired,
} from "../../lib/generated/contracts";
export type Input = string | NonNullable<TurnRequest["action"]>;
export function turn(
  conversation_id: string | undefined,
  input: Input,
  review?: ReviewRequired,
): TurnRequest {
  const reply =
    typeof input !== "string" &&
    (input.kind === "approve" || input.kind === "decline");
  if (reply && (!review || !conversation_id)) throw Error("Missing review");
  return {
    turn_id: crypto.randomUUID(),
    conversation_id,
    ...(typeof input === "string" ? { text: input } : { action: input }),
    ...(review && (reply || typeof input === "string")
      ? { display_ref: review.display_ref, step: review.step }
      : {}),
  };
}
// Mirrors the server: only these words beside a review place the order.
export function approves({ action, text, display_ref }: TurnRequest) {
  return (
    action?.kind === "approve" ||
    (!!display_ref &&
      [
        "yes",
        "confirm",
        "place the order",
        "haan",
        "haan ji",
        "haanji",
        "haan kar do",
        // Speech to text writes spoken Hindi in its own script.
        "हाँ",
        "हां",
        "हाँ जी",
        "हां जी",
        "हाँ कर दो",
        "हां कर दो",
        "कन्फर्म",
        "कंफर्म",
      ].includes(
        (text ?? "")
          .trim()
          .toLowerCase()
          .replace(/[.!। ]+$/, ""),
      ))
  );
}
export function activeReview(r: ReviewRequired, c: Cart, now: number) {
  return (
    Date.parse(r.expires_at) > now &&
    !!r.display_ref &&
    !!c.items.length &&
    !c.blockers.length &&
    c.total_paise <= c.max_total_paise &&
    (r.step === "review" || c.total_paise > 200000) &&
    JSON.stringify(c) === JSON.stringify(r.cart)
  );
}
export function validOffer(r: ReplacementRequired, c: Cart, now: number) {
  return (
    Date.parse(r.expires_at) > now &&
    r.cart_id === c.cart_id &&
    r.expected_cart_version === c.cart_version &&
    r.restaurant_id !== c.restaurant_id
  );
}
