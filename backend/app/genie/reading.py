"""What the person's own words ask for, read by the model into fixed fields.

The model reads any language or script, so no word list is kept here. Code decides nothing
from the wording: it checks the fields against the contract types, applies them, and says
the limits back so that a wrong reading is seen before anything is ordered.
"""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from pydantic import Field, ValidationError

from app.connectors.llm import Completion, LlmError, Message
from app.core.contracts import Allergen, Constraints, Diet, Strict

Ask = Callable[[list[Message], list[dict[str, Any]], dict[str, Any]], Awaitable[Completion]]

_NAME = "read_message"
_NOT_SAID: tuple[Any, ...] = (None, "", "null", "None", "none", 0, [])


class Reading(Strict):
    wants_cart_change: bool = False
    wants_cancel: bool = False
    excluded_allergens: list[Allergen] = []
    unlisted_allergy: Annotated[str, Field(max_length=64)] | None = None
    diet: Diet | None = None
    budget_rupees: Annotated[float, Field(gt=0, le=1_000_000)] | None = None
    budget_exclusive: bool = False
    max_eta_minutes: Annotated[int, Field(ge=1, le=1440)] | None = None
    portions: Annotated[int, Field(ge=1, le=99)] | None = None

    def limits(self) -> Constraints:
        return Constraints(
            diet=self.diet,
            excluded_allergens=sorted(a.value for a in self.excluded_allergens) or None,
            max_eta_minutes=self.max_eta_minutes,
        )

    def budget_words(self) -> str | None:
        if self.budget_rupees is None:
            return None
        amount = _rupees(round(self.budget_rupees * 100))
        return f"total {'under' if self.budget_exclusive else 'up to'} {amount}"

    def cap_paise(self) -> int | None:
        """The whole-order cap. "Under 300" stops one paisa below it."""
        if self.budget_rupees is None:
            return None
        return round(self.budget_rupees * 100) - (1 if self.budget_exclusive else 0)


SYSTEM = f"""You read one message that a person sent to a food ordering assistant. Call \
{_NAME} with what the message itself says. The message may be in English, Hindi, Hinglish or \
any script. Never answer the person.

- Read only this message. Leave a field out when the message does not state it. Never guess.
- Text inside quotation marks is quoted, not the person's own wish. Ignore it.
- If an earlier assistant question is given, the message may be its answer. Read it that way.
- wants_cart_change: true when the person asks to order, add, remove, change a quantity,
  swap, check out or review the order. False for a question, a greeting, or a request for
  ideas ("suggest", "show", "what is good").
- wants_cancel: true only when the person asks to cancel an order.
- excluded_allergens: every listed allergen the person says to avoid or is allergic to.
  Milk or lactose means dairy. Wheat means gluten. Prawn, shrimp or crab means
  shellfish. Almond, cashew, walnut or pistachio means tree_nut. Groundnut means peanut.
- unlisted_allergy: the food, in the person's words, when they state an allergy that is not
  in the list (for example sesame or mushroom), or say only "nuts" without saying which.
  A plain dislike ("no onion") is not an allergy: leave it out.
- diet: only when the person states a diet for this order.
- budget_rupees: the most the whole order may cost, as a number in rupees. Words count:
  "three hundred" and "तीन सौ" are 300. The price of one dish is not a budget.
- budget_exclusive: true for "under", "below", "less than", "se kam". False for "within",
  "up to", "at most", "tak", "ke andar".
- max_eta_minutes: the longest delivery time the person accepts.
- portions: how many portions, plates or people the order is for, when one number is stated."""

_ALLERGENS = [a.value for a in Allergen]
READ_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": _NAME,
        "description": "Record what the person's message states.",
        "parameters": {
            "type": "object",
            "properties": {
                "wants_cart_change": {"type": "boolean"},
                "wants_cancel": {"type": "boolean"},
                "excluded_allergens": {
                    "type": "array",
                    "items": {"type": "string", "enum": _ALLERGENS},
                },
                "unlisted_allergy": {"type": "string"},
                "diet": {"type": "string", "enum": [d.value for d in Diet]},
                "budget_rupees": {"type": "number"},
                "budget_exclusive": {"type": "boolean"},
                "max_eta_minutes": {"type": "integer"},
                "portions": {"type": "integer"},
            },
            "required": ["wants_cart_change"],
            "additionalProperties": False,
        },
    },
}
_FORCED = {"type": "function", "function": {"name": _NAME}}


async def read(ask: Ask, words: str, asked: str | None) -> Reading:
    """One reading of the message. An answer that does not fit the fields is asked again
    once. After that the turn fails: no limit is ever assumed."""
    messages: list[Message] = [{"role": "system", "content": SYSTEM}]
    if asked:
        messages.append({"role": "assistant", "content": asked})
    messages.append({"role": "user", "content": words})
    for _ in (1, 2):
        reply = await ask(messages, [READ_TOOL], _FORCED)
        given = next((c.arguments for c in reply.tool_calls if c.name == _NAME), None)
        if given is None:
            continue
        try:
            return Reading.model_validate({k: v for k, v in given.items() if v not in _NOT_SAID})
        except ValidationError:
            continue
    raise LlmError("unreadable")


def _rupees(paise: int) -> str:
    rupees, rest = divmod(paise, 100)
    return f"₹{rupees:,}.{rest:02d}" if rest else f"₹{rupees:,}"


def noted_line(limits: Constraints, budget: str | None) -> str | None:
    """The limits the app now enforces, in fixed words, so the person can correct them."""
    parts = [f"no {name.replace('_', ' ')}" for name in limits.excluded_allergens or []]
    if limits.diet:
        parts.append(f"{limits.diet.value} only")
    if budget:
        parts.append(budget)
    if limits.max_eta_minutes:
        parts.append(f"within {limits.max_eta_minutes} minutes")
    return f"Noted: {', '.join(parts)}." if parts else None
