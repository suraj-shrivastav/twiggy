"""The only words that place an order without a tap.

Placing an order cannot be undone by Genie, so approval is not left to a model's reading:
the whole message must be one of these phrases. Everything else the person says is read by
`app.genie.reading`. To accept another phrase or language, add it here.
"""

import unicodedata

PHRASES = frozenset(
    {
        "yes", "confirm", "place the order",
        "haan", "haan ji", "haanji", "haan kar do",
        "हां", "हां जी", "हां कर दो", "कन्फर्म", "कंफर्म",
    }
)  # fmt: skip


def is_affirmative(text: str) -> bool:
    """A standalone approval. A question mark is not stripped: "confirm?" asks."""
    said = unicodedata.normalize("NFC", text).replace("ँ", "ं")  # One spelling of the nasal sign.
    return said.strip().casefold().rstrip(".!। ") in PHRASES
