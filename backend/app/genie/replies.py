"""Every sentence the code writes itself, in the two ways Genie answers.

The reader names the language of the message. Nothing here reads the person's words: a new
language is one more entry in each line, and no rule changes.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Literal, get_args
from zoneinfo import ZoneInfo

from app.core.contracts import Cart, Constraints

# en: English. hinglish: Hindi in Roman letters with English words. Hindi in any script is
# answered in hinglish, which every screen and the voice read.
Language = Literal["en", "hinglish"]
LANGUAGES: tuple[Language, ...] = get_args(Language)
INDIA = ZoneInfo("Asia/Kolkata")


def _line(en: str, hinglish: str) -> dict[Language, str]:
    return {"en": en, "hinglish": hinglish}


LINES: dict[str, dict[Language, str]] = {
    "not_placed": _line(
        "Okay, I did not place the order.",
        "Theek hai, maine order place nahi kiya.",
    ),
    "placed": _line(
        "Your order is placed.",
        "Aapka order place ho gaya hai.",
    ),
    "scheduled": _line(
        "Your order is scheduled for {at}. It will be placed then.",
        "Aapka order {at} ke liye schedule ho gaya hai. Tab place hoga.",
    ),
    "confirm_again": _line(
        "This order is above ₹2,000. Please confirm {total} again.",
        "Yeh order ₹2,000 se upar hai. {total} ko dobara confirm kijiye.",
    ),
    "cleared": _line(
        "I cleared the cart. Tell me what to add.",
        "Maine cart khaali kar diya. Bataiye kya add karna hai.",
    ),
    "unknown_allergy": _line(
        'I do not recognise "{food}" as an allergen. Which one do you mean?',
        '"{food}" meri allergen list mein nahi hai. Aapka matlab kaunsa hai?',
    ),
    "ask_what": _line(
        "Tell me a dish, a cuisine or a budget. What are you in the mood for?",
        "Koi dish, cuisine ya budget bataiye. Aaj kya khane ka mann hai?",
    ),
    "ask_which": _line(
        "Which dish do you mean?",
        "Aap kaunsi dish ki baat kar rahe hain?",
    ),
    "nothing_milder": _line(
        "Nothing in your cart can be milder: it is already at the lowest spice level. "
        "I changed nothing.",
        "Aapke cart mein sab kuch pehle se sabse kam teekha hai. Maine kuch nahi badla.",
    ),
    "nothing_spicier": _line(
        "Nothing in your cart can be spicier: it is already at the highest spice level. "
        "I changed nothing.",
        "Aapke cart mein sab kuch pehle se sabse zyada teekha hai. Maine kuch nahi badla.",
    ),
    "unfinished": _line(
        "I could not finish that. Please ask again with fewer steps.",
        "Yeh poora nahi ho paya. Kam steps mein dobara puchhiye.",
    ),
    "address": _line(
        "Your order goes to {label}: {street}, {locality}, {city}.",
        "Aapka order {label} par jayega: {street}, {locality}, {city}.",
    ),
    "no_address": _line(
        "You have no saved address. Add one in your profile.",
        "Aapka koi address saved nahi hai. Profile mein address add kijiye.",
    ),
    "review": _line(
        'Your order is {dishes}, total {total}, to be placed now. Say "confirm" or press '
        "Confirm order in your cart.",
        "Aapka order hai {dishes}, total {total}, abhi place hoga. Place karne ke liye "
        '"confirm" boliye ya cart mein Confirm order dabaiye.',
    ),
    "review_later": _line(
        'Your order is {dishes}, total {total}, to be placed on {at}. Say "confirm" or '
        "press Schedule order in your cart.",
        "Aapka order hai {dishes}, total {total}, {at} ko place hoga. Schedule karne ke "
        'liye "confirm" boliye ya cart mein Schedule order dabaiye.',
    ),
    "and": _line(
        "and",
        "aur",
    ),
    "noted": _line(
        "Noted: {parts}.",
        "Note kar liya: {parts}.",
    ),
    "no_allergen": _line(
        "no {name}",
        "{name} nahi",
    ),
    "diet_only": _line(
        "{diet} only",
        "sirf {diet}",
    ),
    "budget_under": _line(
        "total under {amount}",
        "total {amount} se kam",
    ),
    "budget_up_to": _line(
        "total up to {amount}",
        "total {amount} tak",
    ),
    "within": _line(
        "within {minutes} minutes",
        "{minutes} minute ke andar",
    ),
    "remember_like": _line(
        "I will remember you like {term}",
        "yaad rahega ki aapko {term} pasand hai",
    ),
    "remember_dislike": _line(
        "I will remember you do not like {term}",
        "yaad rahega ki aapko {term} pasand nahi",
    ),
    "why_match": _line(
        "Matches your request.",
        "Aapki request se match karta hai.",
    ),
    "why_usual": _line(
        "You have ordered this {times} times.",
        "Aapne yeh {times} baar order kiya hai.",
    ),
    "why_like": _line(
        "You said you like {term}.",
        "Aapne kaha tha aapko {term} pasand hai.",
    ),
    # On a card the model chose for the weather. The city and the figure come from the reading.
    "why_weather_clear": _line(
        "Clear skies in {city}, {temperature}.",
        "{city} mein aasman saaf hai, {temperature}.",
    ),
    "why_weather_cloudy": _line(
        "Cloudy in {city}, {temperature}.",
        "{city} mein badal chhaye hain, {temperature}.",
    ),
    "why_weather_rain": _line(
        "Raining in {city}, {temperature}.",
        "{city} mein baarish ho rahi hai, {temperature}.",
    ),
    "why_weather_storm": _line(
        "Thunderstorm in {city}, {temperature}.",
        "{city} mein aandhi aur baarish hai, {temperature}.",
    ),
    "why_weather_fog": _line(
        "Foggy in {city}, {temperature}.",
        "{city} mein kohra hai, {temperature}.",
    ),
    "why_weather_hot": _line(
        "Hot in {city}, {temperature}.",
        "{city} mein garmi hai, {temperature}.",
    ),
    "why_weather_cold": _line(
        "Cold in {city}, {temperature}.",
        "{city} mein thand hai, {temperature}.",
    ),
    "why_time": _line(
        "It is {meal} time.",
        "Abhi {meal} ka time hai.",
    ),
    "cap_stays": _line(
        "Your order cap is {amount}. To change it, tell me the new amount or set it "
        "under Manage draft.",
        "Aapka order cap {amount} hai. Badalne ke liye naya amount bataiye ya Manage "
        "draft mein set kijiye.",
    ),
}


def say(key: str, language: Language = "en", **values: Any) -> str:
    return LINES[key][language].format(**values)


def rupees(paise: int) -> str:
    whole, rest = divmod(paise, 100)
    return f"₹{whole:,}.{rest:02d}" if rest else f"₹{whole:,}"


def celsius(degrees: float) -> str:
    return f"{round(degrees)}°C"


def said_time(at: datetime) -> str:
    """A moment in the words shown and read aloud, in India time."""
    local = at.astimezone(INDIA)
    hour, half = local.hour % 12 or 12, "am" if local.hour < 12 else "pm"
    return f"{local:%A} {local.day} {local:%B}, {hour}:{local:%M} {half}"


def noted_line(
    limits: Constraints,
    budget: tuple[int, bool] | None,
    language: Language = "en",
    likes: Sequence[str] = (),
    dislikes: Sequence[str] = (),
) -> str | None:
    """The limits the app now enforces and the tastes it saved, in fixed words, so the person
    can correct them.
    `budget` is the amount in paise and whether the order must stay under it."""
    parts = [
        say("no_allergen", language, name=name.replace("_", " "))
        for name in limits.excluded_allergens or []
    ]
    if limits.diet:
        parts.append(say("diet_only", language, diet=limits.diet.value))
    if budget:
        key = "budget_under" if budget[1] else "budget_up_to"
        parts.append(say(key, language, amount=rupees(budget[0])))
    if limits.max_eta_minutes:
        parts.append(say("within", language, minutes=limits.max_eta_minutes))
    parts += [say("remember_like", language, term=t) for t in likes]
    parts += [say("remember_dislike", language, term=t) for t in dislikes]
    return say("noted", language, parts=", ".join(parts)) if parts else None


def review_line(cart: Cart, order_at: datetime | None = None, language: Language = "en") -> str:
    """What the person is about to approve, in fixed words. It is shown and read aloud, so
    the dishes, counts and total come from the cart and never from the model."""
    dishes = [f"{item.quantity} {item.name}" for item in cart.items]
    joined = f" {say('and', language)} ".join(
        [", ".join(dishes[:-1]), dishes[-1]] if len(dishes) > 1 else dishes
    )
    total = rupees(cart.total_paise)
    if order_at is None:
        return say("review", language, dishes=joined, total=total)
    return say("review_later", language, dishes=joined, total=total, at=said_time(order_at))
