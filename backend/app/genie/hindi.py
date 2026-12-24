"""Spoken Hindi arrives from speech to text in Devanagari. The fixed rules read Roman letters.

Each known word is replaced by the Roman spelling the rules already understand, the same way
every time. No model is involved: an allergy or a "yes" must not depend on a rewrite that can
drop a word. Words that are not listed stay as they are, and the model still gets the
original message.
"""

import re
import unicodedata

_WORDS = {
    # Allergens, as app.commerce.policy spells them.
    "मूंगफली": "moongphali", "मुंगफली": "moongphali", "पीनट": "peanut", "पीनट्स": "peanuts",
    "दूध": "doodh", "मिल्क": "milk", "डेयरी": "dairy",
    "अंडा": "anda", "अंडे": "ande", "एग": "egg",
    "गेहूं": "gehun", "गेहू": "gehu", "ग्लूटेन": "gluten",
    "काजू": "kaju", "बादाम": "badam", "अखरोट": "akhrot", "पिस्ता": "pista",
    "झींगा": "jhinga", "सोया": "soya", "नट्स": "nuts",
    # Refusing and allergy.
    "नहीं": "nahi", "नही": "nahi", "मत": "mat", "बिना": "bina",
    "एलर्जी": "allergy", "अलर्जी": "allergy", "एलर्जिक": "allergy",
    "लेकिन": "lekin", "मगर": "magar",
    # Small words the rules look for beside a number or an allergen.
    "से": "se", "की": "ki", "के": "ke", "अंदर": "andar", "तक": "tak", "कम": "kam",
    "में": "mein", "और": "aur",
    "रुपये": "rupaye", "रुपए": "rupaye", "रूपये": "rupaye", "रुपया": "rupaye",
    "मिनट": "minute",
    # Yes.
    "हां": "haan", "जी": "ji", "कर": "kar", "करो": "karo", "करना": "karna",
    "कन्फर्म": "confirm", "कंफर्म": "confirm",
    # Counts.
    "एक": "ek", "दो": "do", "तीन": "teen", "चार": "char", "पांच": "paanch",
    "प्लेट": "plate", "प्लेट्स": "plates",
    # Diet.
    "शाकाहारी": "shakahari", "वेज": "veg", "जैन": "jain",
    # Ordering and asking.
    "मंगवाओ": "mangwao", "मंगवा": "mangwa", "मंगवाना": "mangwana", "मंगवाइए": "mangwaiye",
    "हटा": "hata", "हटाओ": "hata", "डाल": "daal", "बदल": "badal",
    "बताओ": "batao", "दिखाओ": "dikhao", "सुझाओ": "sujhao",
    "ऑर्डर": "order", "आर्डर": "order", "ऐड": "add", "एड": "add",
    "कैंसिल": "cancel", "रद्द": "cancel",
}  # fmt: skip
_DIGITS = str.maketrans("०१२३४५६७८९।", "0123456789.")
_RUN = re.compile(r"[\u0900-\u0963\u0966-\u097F]+")


def _key(word: str) -> str:
    """One spelling per word: the nasal sign has two forms, and the nukta is optional."""
    return unicodedata.normalize("NFC", word).replace("ँ", "ं").replace("़", "")


_KNOWN = {_key(word): roman for word, roman in _WORDS.items()}


def romanise(text: str) -> str:
    return _RUN.sub(
        lambda run: _KNOWN.get(_key(run[0]), run[0]),
        unicodedata.normalize("NFC", text).translate(_DIGITS),
    )
