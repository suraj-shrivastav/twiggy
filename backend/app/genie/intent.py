"""What code, not the model, reads from the person's own authenticated words.

Every reader returns None when the words allow more than one reading, so the caller asks.
"""

import re

from app.commerce.policy import ALLERGEN_ALIASES
from app.core.contracts import Constraints, Diet
from app.genie.hindi import romanise

_AFFIRMATIVES = frozenset(
    {"yes", "confirm", "place the order", "haan", "haan ji", "haanji", "haan kar do"}
)
_QUOTED = re.compile(r'"[^"]*"|“[^”]*”')

_CURRENCY = r"(?:₹|rs\.?|inr)"
_AMOUNT = re.compile(
    rf"(?<![\w])(?P<word>under|below|less than|within|up to|upto|at most|maximum|max|"
    rf"budget is|budget of|budget)\s*:?\s*(?P<before>{_CURRENCY})?\s*"
    rf"(?P<number>\d[\d,]*(?:\.\d{{1,2}})?)\s*(?P<after>rupees|{_CURRENCY})?"
    # Other units are not money.
    rf"(?!\s*(?:min|minute|minutes|mins|km|star|stars|cal|calories|kcal|people)\b)(?![\d,.])",
)
_STRICT = frozenset({"under", "below", "less than", "se kam"})
_NEGATION = re.compile(r"\b(?:not|no|don't|dont|never)\s+$")
# Hinglish puts the cap after the number. Only a currency word may sit between them,
# so "30 minute ke andar" is not money.
_HINGLISH_AMOUNT = re.compile(
    r"(?<![\w.])(?P<number>\d[\d,]*)\s*(?:rupaye|rupees|rs)?\s*"
    r"(?P<word>ke andar|tak|se kam)\b(?!\s*₹)"
)
# "do" alone is a verb ("kar do"), so a Hindi count needs a plate or portion after it.
_PLATES = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5}
_PLATE = re.compile(rf"\b(?P<count>{'|'.join(_PLATES)})\s+(?:plate|plates|portion)\b")

_NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}
_COUNT = re.compile(rf"(?<![\w₹.,])(?P<count>\d{{1,3}}|{'|'.join(_NUMBERS)})(?![\w.,])")
_NOT_A_COUNT = re.compile(r"\s*(?:min|minute|minutes|mins|km|star|stars|rupees|rs)\b")
_PEOPLE = re.compile(r"\bfor\s+$")
_MORE = re.compile(r"\s*more\b")
_OR = re.compile(r"\s+or\b")  # "one or two" names two counts.
# "one" is often a pronoun ("the first one"). It counts only right after these words.
_BEFORE_ONE = re.compile(r"\b(?:order|add|get|get me|want|make it|make that|just|only)\s+$")


def is_affirmative(text: str) -> bool:
    """A standalone approval. A question mark is not stripped: "confirm?" asks."""
    text = romanise(text)
    return text.strip().casefold().rstrip(".! ") in _AFFIRMATIVES


def budget_cap_paise(text: str) -> int | None:
    """The one whole-order cap the person typed, in paise."""
    text = romanise(text)
    plain = _QUOTED.sub(" ", text).casefold()
    # "under 300 tak" states one cap twice, so a number counts once.
    by_number = {
        m.start("number"): m
        for pattern in (_HINGLISH_AMOUNT, _AMOUNT)
        for m in pattern.finditer(plain)
    }
    matches = list(by_number.values())
    if len(matches) != 1:
        return None
    found = matches[0]
    if _NEGATION.search(plain[: found.start()]):
        return None
    paise = round(float(found["number"].replace(",", "")) * 100)
    return paise - 1 if found["word"] in _STRICT else paise


def stated_quantity(text: str) -> int | None:
    """The one item count in the words. Money, times and head counts are not counts."""
    text = romanise(text)
    plain = _AMOUNT.sub(" ", _HINGLISH_AMOUNT.sub(" ", _QUOTED.sub(" ", text).casefold()))
    counts = {_PLATES[m["count"]] for m in _PLATE.finditer(plain)}
    for found in _COUNT.finditer(plain):
        before, end = plain[: found.start()], found.end()
        if _NOT_A_COUNT.match(plain, end) or _MORE.match(plain, end) or _PEOPLE.search(before):
            continue
        if found["count"] == "one" and not (_BEFORE_ONE.search(before) or _OR.match(plain, end)):
            continue
        counts.add(_NUMBERS.get(found["count"]) or int(found["count"]))
    if len(counts) != 1:
        return None
    return counts.pop() or None


_STEP_WORDS = _NUMBERS | _PLATES
_N = rf"(\d{{1,2}}|{'|'.join(_STEP_WORDS)})"
_NOT_THE_CART = r"(?!(?:\s+\w+){0,2}\s+(?:spice|budget|price|limit)\b)"
# Each pattern is one way to say "more" or "less" of a dish, with the sign of the step.
_STEPS = [
    (re.compile(rf"(?<![\w₹.,]){_N}\s+(?:more|aur)\b"), 1),
    (re.compile(rf"(?:(?<![\w.,])\+\s*|\bplus\s+){_N}(?![\w.,])"), 1),
    (re.compile(rf"\bincrease\b{_NOT_THE_CART}(?:(?:\s+\w+){{0,3}}?\s+by\s+{_N}\b)?"), 1),
    (re.compile(r"\banother(?:\s+(?:one|plate|portion)\b|\s*$)()"), 1),
    (re.compile(rf"(?<![\w₹.,]){_N}\s+(?:less|fewer|kam)\b"), -1),
    (
        re.compile(rf"\b(?:reduce|decrease)\b{_NOT_THE_CART}(?:(?:\s+\w+){{0,3}}?\s+by\s+{_N}\b)?"),
        -1,
    ),
]


def stated_step(text: str) -> int | None:
    """How many more (or fewer, as a negative number) the words ask for. The app adds this
    to the quantity in the cart, so the model never does the sum. Two steps mean: ask."""
    text = romanise(text)
    plain = _AMOUNT.sub(" ", _HINGLISH_AMOUNT.sub(" ", _QUOTED.sub(" ", text).casefold()))
    steps = []
    for pattern, sign in _STEPS:
        for found in pattern.finditer(plain):
            said = found[1]
            count = 1 if not said else _STEP_WORDS.get(said) or int(said)
            steps.append(sign * count)
    return steps[0] if len(steps) == 1 and steps[0] else None


_FOR = re.compile(
    rf"\bfor\s+(?P<count>\d{{1,2}}|{'|'.join(_NUMBERS)})(?:\s+(?:people|persons|of us))?"
    r"(?![\w.,])(?!\s*(?:min|minute|minutes|mins|km|rupees|rs|days?|hours?)\b)"
)


def portions(text: str) -> int | None:
    """How many portions the words ask for: an item count, or the people it is for.

    Only for narrowing what is suggested. A cart quantity still needs `stated_quantity`.
    """
    text = romanise(text)
    plain = _AMOUNT.sub(" ", _QUOTED.sub(" ", text).casefold())
    people = {_NUMBERS.get(m["count"]) or int(m["count"]) for m in _FOR.finditer(plain)}
    return stated_quantity(text) or (people.pop() if len(people) == 1 else None) or None


_AVOID = re.compile(r"\b(?P<cue>no|without|allergic to|allergy to)\s+(?P<rest>[a-z_ ,]+)")
_SUFFIXED = re.compile(r"\b(?P<word>[a-z_]+)[ -](?:free|allergy)\b")
_DIETS = (
    (re.compile(r"\bjain\b"), Diet.JAIN),
    (re.compile(r"\beggetarian\b"), Diet.EGGETARIAN),
    (re.compile(r"(?<!non )(?<!non-)(?<!not )\b(?:veg|vegetarian|shakahari)\b"), Diet.VEG),
)
_ETA = re.compile(r"\b(?:in|within|under)\s+(\d{1,3})\s*(?:min|mins|minute|minutes)\b")
_HINGLISH_ETA = re.compile(r"\b(\d{1,3})\s*(?:min|mins|minute|minutes)\s*(?:mein|me|ke andar)\b")
_CHANGE = re.compile(
    r"\b(?:order|add|get me|buy|book|want|make|swap|replace|remove|delete|change|"
    r"check ?out|review|place|i'll have|i will have|cancel|"
    r"mangwa\w*|hata|daal do|badal)\b"
)
_ASKING = re.compile(r"\b(?:suggest|recommend|show|find|what|which|batao|dikhao|sujhao)\b")
_REQUEST = re.compile(r"\b(?:order|add|mangwa\w*)\b")
_REFUSING = re.compile(r"\bmat\s+(?:karo|karna|mangwao|mangwana)\b")
# A Hinglish clause with a negation or "allergy" excludes every allergen named in it.
# Matching only the word beside the cue misses "moongphali bilkul nahi". Excluding too
# much is the safe direction.
_CUE = re.compile(r"\b(?:nahi|nahin|mat|bina|allergy)\b")
_CLAUSE = re.compile(r"[.;!?]|\b(?:lekin|magar|but|par)\b")  # Not commas: they list items.
_NAMED = re.compile(rf"\b(?:{'|'.join(sorted(ALLERGEN_ALIASES, key=len, reverse=True))})\b")
# Only to ask about an allergy that no alias matches.
_ALLERGIC = re.compile(r"(?P<item>[^\s,]+)\s+(?:se|ki) allergy\b")
_NUTS = re.compile(r"\bnuts?\b")


def stated_limits(text: str) -> tuple[Constraints, str | None]:
    """Limits typed by the person, and the first allergy word that was not recognised."""
    text = romanise(text)
    plain = _QUOTED.sub(" ", text).casefold()
    found: set[str] = set()
    unknown: str | None = None

    def read(part: str, must_know: bool) -> None:
        nonlocal unknown
        words = part.split()[:2]
        if not words:
            return
        label = ALLERGEN_ALIASES.get(" ".join(words)) or ALLERGEN_ALIASES.get(words[0])
        if label:
            found.add(label.value)
        elif must_know or words[0] in ("nut", "nuts"):  # Which nuts? Never guess.
            unknown = unknown or words[0]

    for match in _AVOID.finditer(plain):
        for position, part in enumerate(re.split(r",| and | or ", match["rest"])):
            # Only the first item after "allergic to" is certainly meant as an allergen.
            read(part, match["cue"].startswith("allerg") and position == 0)
    for match in _SUFFIXED.finditer(plain):
        if match["word"] in ("se", "ki"):  # Hinglish "se allergy": read below.
            continue
        read(match["word"], match[0].endswith("allergy"))
    for clause in _CLAUSE.split(plain):
        if not _CUE.search(clause):
            continue
        found.update(ALLERGEN_ALIASES[name].value for name in _NAMED.findall(clause))
        rest = _NAMED.sub(",", clause)
        if asked := _ALLERGIC.search(rest) or _NUTS.search(rest):
            unknown = unknown or asked.groupdict().get("item") or asked[0]
    diet = next((value for pattern, value in _DIETS if pattern.search(plain)), None)
    eta = _ETA.search(plain) or _HINGLISH_ETA.search(plain)
    limits = Constraints(
        excluded_allergens=sorted(found) or None,
        diet=diet,
        max_eta_minutes=int(eta[1]) if eta else None,
    )
    return limits, unknown


def asks_for_change(text: str) -> bool:
    """Whether the words ask to build or edit an order, not just to hear about food."""
    text = romanise(text)
    plain = _QUOTED.sub(" ", text).casefold()
    if _REFUSING.search(plain) or (_ASKING.search(plain) and not _REQUEST.search(plain)):
        return False
    return bool(_CHANGE.search(plain)) or stated_step(text) is not None
