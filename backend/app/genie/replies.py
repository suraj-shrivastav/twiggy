"""Every sentence the code writes itself, in the three ways people write to Genie.

The reader names the language of the message. Nothing here reads the person's words: a new
language is one more entry in each line, and no rule changes.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Literal, get_args
from zoneinfo import ZoneInfo

from app.core.contracts import Cart, Constraints

# en: English. hinglish: Hindi in Roman letters, or mixed with English. hi: Devanagari.
Language = Literal["en", "hinglish", "hi"]
LANGUAGES: tuple[Language, ...] = get_args(Language)
INDIA = ZoneInfo("Asia/Kolkata")


def _line(en: str, hinglish: str, hi: str) -> dict[Language, str]:
    return {"en": en, "hinglish": hinglish, "hi": hi}


LINES: dict[str, dict[Language, str]] = {
    "not_placed": _line(
        "Okay, I did not place the order.",
        "Theek hai, maine order place nahi kiya.",
        "ठीक है, मैंने ऑर्डर नहीं किया।",
    ),
    "placed": _line(
        "Your simulated order is placed.",
        "Aapka simulated order place ho gaya hai.",
        "आपका सिम्युलेटेड ऑर्डर हो गया है।",
    ),
    "scheduled": _line(
        "Your order is scheduled for {at}. It will be placed then.",
        "Aapka order {at} ke liye schedule ho gaya hai. Tab place hoga.",
        "आपका ऑर्डर {at} के लिए शेड्यूल हो गया है। तब ऑर्डर किया जाएगा।",
    ),
    "confirm_again": _line(
        "This order is above ₹2,000. Please confirm {total} again.",
        "Yeh order ₹2,000 se upar hai. {total} ko dobara confirm kijiye.",
        "यह ऑर्डर ₹2,000 से ऊपर है। {total} को दोबारा कन्फर्म कीजिए।",
    ),
    "cleared": _line(
        "I cleared the cart. Tell me what to add.",
        "Maine cart khaali kar diya. Bataiye kya add karna hai.",
        "मैंने कार्ट खाली कर दिया। बताइए क्या जोड़ना है।",
    ),
    "unknown_allergy": _line(
        'I do not recognise "{food}" as an allergen. Which one do you mean?',
        '"{food}" meri allergen list mein nahi hai. Aapka matlab kaunsa hai?',
        '"{food}" मेरी एलर्जन सूची में नहीं है। आपका मतलब कौन सा है?',
    ),
    "ask_time": _line(
        'I need the day and the time, for example "tomorrow 8 pm". When should I place it?',
        'Mujhe din aur time dono chahiye, jaise "kal raat 8 baje". Kab order karun?',
        'मुझे दिन और समय दोनों चाहिए, जैसे "कल रात 8 बजे"। कब ऑर्डर करूं?',
    ),
    "unfinished": _line(
        "I could not finish that. Please ask again with fewer steps.",
        "Yeh poora nahi ho paya. Kam steps mein dobara puchhiye.",
        "यह पूरा नहीं हो पाया। कम चरणों में दोबारा पूछिए।",
    ),
    "address": _line(
        "Your order goes to {label}: {street}, {locality}, {city}.",
        "Aapka order {label} par jayega: {street}, {locality}, {city}.",
        "आपका ऑर्डर {label} पर जाएगा: {street}, {locality}, {city}।",
    ),
    "no_address": _line(
        "You have no saved address. Add one in your profile.",
        "Aapka koi address saved nahi hai. Profile mein address add kijiye.",
        "आपका कोई पता सेव नहीं है। प्रोफ़ाइल में पता जोड़िए।",
    ),
    "review": _line(
        'Your order is {dishes}, total {total}. Say "confirm" or tap Approve to place it.',
        'Aapka order hai {dishes}, total {total}. Place karne ke liye "confirm" boliye ya '
        "Approve dabaiye.",
        'आपका ऑर्डर है {dishes}, कुल {total}। ऑर्डर करने के लिए "कन्फर्म" बोलिए या Approve दबाइए।',
    ),
    "review_later": _line(
        "Your order is {dishes}, total {total}, to be placed on {at}. "
        'Say "confirm" or tap Approve to schedule it.',
        "Aapka order hai {dishes}, total {total}, {at} ko place hoga. "
        'Schedule karne ke liye "confirm" boliye ya Approve dabaiye.',
        "आपका ऑर्डर है {dishes}, कुल {total}, {at} को ऑर्डर होगा। "
        'शेड्यूल करने के लिए "कन्फर्म" बोलिए या Approve दबाइए।',
    ),
    "and": _line("and", "aur", "और"),
    "noted": _line("Noted: {parts}.", "Note kar liya: {parts}.", "नोट कर लिया: {parts}।"),
    "no_allergen": _line("no {name}", "{name} nahi", "{name} नहीं"),
    "diet_only": _line("{diet} only", "sirf {diet}", "सिर्फ़ {diet}"),
    "budget_under": _line("total under {amount}", "total {amount} se kam", "कुल {amount} से कम"),
    "budget_up_to": _line("total up to {amount}", "total {amount} tak", "कुल {amount} तक"),
    "within": _line(
        "within {minutes} minutes", "{minutes} minute ke andar", "{minutes} मिनट के अंदर"
    ),
    "order_on": _line("to be ordered on {at}", "{at} ko order hoga", "{at} को ऑर्डर होगा"),
    "remember_like": _line(
        "I will remember you like {term}",
        "yaad rahega ki aapko {term} pasand hai",
        "याद रहेगा कि आपको {term} पसंद है",
    ),
    "remember_dislike": _line(
        "I will remember you do not like {term}",
        "yaad rahega ki aapko {term} pasand nahi",
        "याद रहेगा कि आपको {term} पसंद नहीं",
    ),
    "why_match": _line(
        "Matches your request.", "Aapki request se match karta hai.", "आपकी मांग से मेल खाता है।"
    ),
    "why_usual": _line(
        "You have ordered this {times} times.",
        "Aapne yeh {times} baar order kiya hai.",
        "आपने यह {times} बार ऑर्डर किया है।",
    ),
    "why_like": _line(
        "You said you like {term}.",
        "Aapne kaha tha aapko {term} pasand hai.",
        "आपने कहा था आपको {term} पसंद है।",
    ),
}

ALLERGENS_HI = {
    "dairy": "दूध",
    "egg": "अंडा",
    "gluten": "ग्लूटेन",
    "peanut": "मूंगफली",
    "shellfish": "शेलफिश",
    "soy": "सोया",
    "tree_nut": "मेवे",
}


def say(key: str, language: Language = "en", **values: Any) -> str:
    return LINES[key][language].format(**values)


def rupees(paise: int) -> str:
    whole, rest = divmod(paise, 100)
    return f"₹{whole:,}.{rest:02d}" if rest else f"₹{whole:,}"


def said_time(at: datetime) -> str:
    """A moment in the words shown and read aloud, in India time."""
    local = at.astimezone(INDIA)
    hour, half = local.hour % 12 or 12, "am" if local.hour < 12 else "pm"
    return f"{local:%A} {local.day} {local:%B}, {hour}:{local:%M} {half}"


def noted_line(
    limits: Constraints,
    budget: tuple[int, bool] | None,
    order_at: datetime | None = None,
    language: Language = "en",
    likes: Sequence[str] = (),
    dislikes: Sequence[str] = (),
) -> str | None:
    """The limits the app now enforces and the tastes it saved, in fixed words, so the person
    can correct them.
    `budget` is the amount in paise and whether the order must stay under it."""
    parts = [
        say(
            "no_allergen",
            language,
            name=ALLERGENS_HI[name] if language == "hi" else name.replace("_", " "),
        )
        for name in limits.excluded_allergens or []
    ]
    if limits.diet:
        parts.append(say("diet_only", language, diet=limits.diet.value))
    if budget:
        key = "budget_under" if budget[1] else "budget_up_to"
        parts.append(say(key, language, amount=rupees(budget[0])))
    if limits.max_eta_minutes:
        parts.append(say("within", language, minutes=limits.max_eta_minutes))
    if order_at:
        parts.append(say("order_on", language, at=said_time(order_at)))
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
