"""Pure, fail-closed rules shared by search, cart, preview, placement and ranking."""

from dataclasses import dataclass, field
from datetime import time
from math import ceil

from app.core.contracts import Allergen, Diet, ErrorCode, VegType

# Strictest first: each diet allows everything the one before it allows.
_STRICTNESS = [Diet.JAIN, Diet.VEG, Diet.EGGETARIAN, Diet.NONVEG]


@dataclass(frozen=True)
class Rules:
    diet: Diet
    excluded: frozenset[Allergen] = field(default_factory=frozenset)


@dataclass(frozen=True)
class DishFacts:
    veg_type: VegType | None
    jain_friendly: bool | None
    allergens: frozenset[Allergen]
    coverage: str
    available: bool
    price_paise: int
    spice_level: int | None


def stricter_diet(one: Diet, other: Diet) -> Diet:
    return min(one, other, key=_STRICTNESS.index)


def is_wider_diet(requested: Diet, bound: Diet) -> bool:
    return _STRICTNESS.index(requested) > _STRICTNESS.index(bound)


def diet_allows(diet: Diet, veg_type: VegType | None, jain_friendly: bool | None) -> bool:
    if veg_type is None:
        return False
    if diet is Diet.JAIN:
        return veg_type is VegType.VEG and jain_friendly is True
    if diet is Diet.VEG:
        return veg_type is VegType.VEG
    if diet is Diet.EGGETARIAN:
        return veg_type in (VegType.VEG, VegType.EGG)
    return True


def violations(dish: DishFacts, rules: Rules) -> list[ErrorCode]:
    found = []
    if not dish.available:
        found.append(ErrorCode.DISH_UNAVAILABLE)
    # With an active exclusion, anything short of complete coverage cannot prove absence.
    if rules.excluded and (dish.coverage != "known" or dish.allergens & rules.excluded):
        found.append(ErrorCode.ALLERGEN_BLOCKED)
    if not diet_allows(rules.diet, dish.veg_type, dish.jain_friendly):
        found.append(ErrorCode.DIET_BLOCKED)
    return found


def eta_minutes(prep: int | None, fallback_prep: int | None, km: float | None) -> int | None:
    """Prep plus 60 x 1.25 x km / 20, rounded up. Unknown inputs give no estimate."""
    prep = fallback_prep if prep is None else prep
    if prep is None or km is None:
        return None
    return ceil(round(prep + 60 * 1.25 * km / 20, 6))


def is_open_at(is_open: bool, opens: time | None, closes: time | None, local: time) -> bool:
    """An explicit closure wins. Unknown hours are not open. Windows may cross midnight."""
    if not is_open or opens is None or closes is None:
        return False
    if opens <= closes:
        return opens <= local < closes
    return local >= opens or local < closes
