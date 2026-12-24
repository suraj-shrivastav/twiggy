"""Only a whole, exact phrase approves an order by words."""

import pytest

from app.genie.approval import is_affirmative


@pytest.mark.parametrize(
    "text",
    [
        "yes", "  Yes! ", "CONFIRM.", "place the order", "Place the order!!",
        "haan", "Haan ji.", "haanji", "haan kar do!",
        "हाँ", "हां।", "हाँ जी", "हां कर दो", "कन्फर्म", "कंफर्म",
    ],
)  # fmt: skip
def test_an_exact_phrase_approves(text: str) -> None:
    assert is_affirmative(text)


@pytest.mark.parametrize(
    "text",
    [
        "yes, but make it two", "yes please", "ok", "don't confirm", "confirm?", "yes yes",
        '"yes"', "", "haan ji lekin do plate", "haan ji?", "haan kar do kya?",
        "हाँ लेकिन दो प्लेट", "हाँ?", "नहीं",
    ],
)  # fmt: skip
def test_anything_else_does_not(text: str) -> None:
    assert not is_affirmative(text)
