"""What the person's own words ask for, read by the model into fixed fields.

The model reads any language or script, so no word list is kept here. Code decides nothing
from the wording: it checks the fields against the contract types, applies them, and says
the limits back so that a wrong reading is seen before anything is ordered.
"""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Literal, get_args

from pydantic import Field, ValidationError, field_validator

from app.connectors.llm import Completion, LlmError, Message
from app.core.contracts import Allergen, Constraints, Diet, Strict, Term
from app.genie.replies import LANGUAGES, Language

Ask = Callable[[list[Message], list[dict[str, Any]], dict[str, Any]], Awaitable[Completion]]

Swap = Literal["dish", "milder", "spicier"]
_NAME = "read_message"
_NOT_SAID: tuple[Any, ...] = (None, "", "null", "None", "none", 0, [])
TASTES = 5  # Likes, and dislikes, taken from one message.


class Reading(Strict):
    wants_cart_change: bool = False
    wants_cancel: bool = False
    excluded_allergens: list[Allergen] = []
    unlisted_allergy: Annotated[str, Field(max_length=64)] | None = None
    diet: Diet | None = None
    budget_rupees: Annotated[float, Field(gt=0, le=1_000_000)] | None = None
    budget_exclusive: bool = False
    lifts_budget: bool = False
    max_eta_minutes: Annotated[int, Field(ge=1, le=1440)] | None = None
    portions: Annotated[int, Field(ge=1, le=99)] | None = None
    language: Language | None = None
    asks_address: bool = False
    wants_forget: bool = False
    likes: list[Term] = []
    dislikes: list[Term] = []
    # Asks for food and names no dish, cuisine, restaurant, taste, meal or limit.
    vague_food_request: bool = False
    # Only changes or picks something mentioned earlier, without naming it.
    refers_back: bool = False
    # Asks to replace a dish already in the order: with a named dish, or with a milder or a
    # spicier one. Unset, the model's swap is refused.
    swap: Swap | None = None

    @field_validator("likes", "dislikes", mode="before")
    @classmethod
    def _kept(cls, said: object) -> object:
        """The first five terms that fit. A taste is optional: one that does not fit is
        left out, and the order in the same message is still read."""
        if not isinstance(said, list):
            return said
        fit = [x for x in said if isinstance(x, str) and 0 < len(x.strip()) <= 40]
        return fit[:TASTES]

    def about_taste(self) -> bool:
        """Whether the message states a like or dislike, or asks to forget one."""
        return bool(self.likes or self.dislikes or self.wants_forget)

    def limits(self) -> Constraints:
        return Constraints(
            diet=self.diet,
            excluded_allergens=sorted(a.value for a in self.excluded_allergens) or None,
            max_eta_minutes=self.max_eta_minutes,
        )

    def budget(self) -> tuple[int, bool] | None:
        """The stated amount in paise, and whether the order must stay under it."""
        if self.budget_rupees is None:
            return None
        return round(self.budget_rupees * 100), self.budget_exclusive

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
- If an earlier message and the assistant's question about it are given, the last message
  may be the answer. Then read both messages of the person together as one request.
- wants_cart_change: true when the person asks to order, add, remove, change a quantity,
  swap, check out or review the order. False for a question, a greeting, or a request for
  ideas ("suggest", "show", "what is good").
- wants_cancel: true only when the person asks to cancel an order.
- wants_forget: true only when the person asks Genie to forget a like or dislike it
  remembers ("forget that I dislike mushroom", "mushroom wali baat bhool jao"). What they
  ask to forget goes in neither likes nor dislikes.
- excluded_allergens: every listed allergen the person says to avoid or is allergic to.
  Milk or lactose means dairy. Wheat means gluten. Prawn, shrimp or crab means
  shellfish. Almond, cashew, walnut or pistachio means tree_nut. Groundnut means peanut.
- unlisted_allergy: the food, in the person's words, when they state an allergy that is not
  in the list (for example sesame or mushroom), or say only "nuts" without saying which.
  A plain dislike ("no onion") is not an allergy: leave it out.
- likes, dislikes: a food, ingredient, taste or cuisine the person says they enjoy or do not
  enjoy in general ("I love paneer", "mujhe mushroom pasand nahi"), as one short term in
  English letters, lower case, singular. A choice for this order only ("add paneer tikka",
  "no onion this time") is neither. An allergy goes in the allergy fields and not here.
- diet: only when the person states a diet for this order.
- budget_rupees: the most the whole order may cost, as a number in rupees. Words count:
  "three hundred" and "तीन सौ" are 300. The price of one dish is not a budget.
- lifts_budget: true when the person asks for no price limit, or a higher one, and names
  no amount ("no price cap", "budget ki tension nahi"). With an amount, use budget_rupees.
- budget_exclusive: true for "under", "below", "less than", "se kam". False for "within",
  "up to", "at most", "tak", "ke andar".
- language: how the person wrote this message. "en": English. "hinglish": Hindi or
  Hinglish, in Roman letters or in Devanagari. Say it for every message, except one of a
  word or two that could be either ("ok", "dosa").
- max_eta_minutes: the longest delivery time the person accepts.
- portions: how many portions, plates or people the order is for, when one number is stated.
- vague_food_request: true when the person asks for food and names no dish, cuisine,
  restaurant, taste, meal or limit ("something nice", "kuch accha khila do", "I am hungry").
  False when the message names any of these ("something spicy", "biryani", "a quick
  dinner", "something under 200").
- refers_back: true when the message only changes or picks something mentioned earlier and
  does not name it ("make it two", "the second one", "woh wala", "ek aur"). False when it
  names the dish ("two paneer tikka").
- swap: only when the person asks to replace a dish that is already in their order with
  another one. "milder" or "spicier" when they want a milder or a spicier one in its place
  ("swap the paneer for something less spicy", "paneer ki jagah kuch kam teekha do", "change
  the curry to a spicier one"). "dish" for any other replacement ("swap the paneer for dal
  makhani", "dosa ki jagah idli kar do"). Leave it out when they ask for a new dish or for
  ideas ("add something less spicy", "show me something milder", "something spicy").
- Set neither of these two for a greeting ("hi"), a question about an order or the cart
  ("where is my order", "what's in my cart"), a repeat of a past order ("order the same as
  last time") or a limit alone ("no price limit")."""

_ALLERGENS = [a.value for a in Allergen]
_TASTES = {
    "type": "array",
    "items": {"type": "string", "maxLength": 40},
    "maxItems": TASTES,
}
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
                "lifts_budget": {"type": "boolean"},
                "max_eta_minutes": {"type": "integer"},
                "portions": {"type": "integer"},
                "language": {"type": "string", "enum": list(LANGUAGES)},
                "asks_address": {"type": "boolean"},
                "wants_forget": {"type": "boolean"},
                "likes": _TASTES,
                "dislikes": _TASTES,
                "vague_food_request": {"type": "boolean"},
                "refers_back": {"type": "boolean"},
                "swap": {"type": "string", "enum": list(get_args(Swap))},
            },
            "required": ["wants_cart_change"],
            "additionalProperties": False,
        },
    },
}
_FORCED = {"type": "function", "function": {"name": _NAME}}


async def read(
    ask: Ask,
    words: str,
    asked: str | None,
    said_before: str | None = None,
) -> Reading:
    """One reading of the message. An answer that does not fit the fields is asked again
    once. After that the turn fails: no limit is ever assumed."""
    messages: list[Message] = [{"role": "system", "content": SYSTEM}]
    if asked:  # With what the person said before it, so a short answer completes the request.
        if said_before:
            messages.append({"role": "user", "content": said_before})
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
