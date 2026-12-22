import pytest

from app.commerce.policy import normalize_allergens
from app.core.errors import DomainError


@pytest.mark.parametrize(
    "alias, label",
    [
        ("  Moongphali ", "peanut"),
        ("milk   products", "dairy"),
        ("ANDA", "egg"),
        ("wheat gluten", "gluten"),
        ("prawns", "shellfish"),
        ("soy bean", "soy"),
        ("tree_nuts", "tree_nut"),
        ("Cashew", "tree_nut"),
        ("tree_nut", "tree_nut"),
    ],
)
def test_aliases_normalize_to_canonical_labels(alias, label):
    assert normalize_allergens([alias]) == [label]


def test_result_is_deduplicated_and_sorted():
    assert normalize_allergens(["peanuts", "milk", "groundnut"]) == ["dairy", "peanut"]


@pytest.mark.parametrize("value", ["xyz", "nut", "peanut butter", ""])
def test_unrecognized_values_fail_the_whole_request(value):
    with pytest.raises(DomainError) as refused:
        normalize_allergens(["peanut", value])
    assert refused.value.code == "UNKNOWN_ALLERGEN"
    assert refused.value.details == {"field": "allergens", "value": value}
