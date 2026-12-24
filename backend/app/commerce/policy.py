"""Code-owned diet, allergen and serviceability rules (PRD section 3)."""

from collections.abc import Iterable

from app.core.contracts import Allergen, ErrorCode
from app.core.errors import DomainError

_ALIASES: dict[Allergen, str] = {
    Allergen.DAIRY: "milk,milk products,dairy products,doodh",
    Allergen.EGG: "eggs,anda,ande",
    Allergen.GLUTEN: "wheat gluten,gehu,gehun",
    Allergen.PEANUT: "peanuts,groundnut,groundnuts,moongphali,mungfali",
    Allergen.SHELLFISH: "shell fish,shrimp,prawns,crab,lobster,jheenga,jhinga",
    Allergen.SOY: "soya,soybean,soybeans,soy bean",
    Allergen.TREE_NUT: (
        "tree nut,tree nuts,tree_nuts,almond,almonds,cashew,cashews,walnut,walnuts,"
        "pistachio,pistachios,hazelnut,hazelnuts,kaju,badam,akhrot,pista"
    ),
}
ALLERGEN_ALIASES: dict[str, Allergen] = {
    alias: label
    for label, aliases in _ALIASES.items()
    for alias in [label.value, *aliases.split(",")]
}

# A delivery point farther than this from a city's anchor is outside the service area.
SERVICE_RADIUS_KM = 40.0


def normalize_allergens(values: Iterable[str], field: str = "allergens") -> list[Allergen]:
    """Every value must be recognised, otherwise the whole request fails."""
    found: set[Allergen] = set()
    for value in values:
        label = ALLERGEN_ALIASES.get(" ".join(value.split()).casefold())
        if label is None:
            raise DomainError(ErrorCode.UNKNOWN_ALLERGEN, field=field, value=value[:64])
        found.add(label)
    return sorted(found)
