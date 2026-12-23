"""Strict inputs that guard a destructive write or a database column, and published errors."""

import json

import pytest
from pydantic import ValidationError

from app.api.cart import WebAddInput
from app.core.contracts import AddToCartInput, Constraints, UpdateCartInput
from scripts.export_openapi import build

ADD = {"cart_id": "c", "dish_id": "d", "quantity": 1}
UPDATE = {"items": [], "expected_cart_version": 1}


@pytest.mark.parametrize("value", ["yes", "on", "true", 1])
@pytest.mark.parametrize(
    ("model", "body"), [(WebAddInput, ADD), (AddToCartInput, ADD), (UpdateCartInput, UPDATE)]
)
def test_only_a_json_boolean_allows_replacing_the_cart(model, body, value):
    with pytest.raises(ValidationError):
        model.model_validate_json(json.dumps(body | {"replace_cart": value}))


def test_a_time_limit_fits_its_database_column():
    assert Constraints(max_eta_minutes=2_147_483_647)
    with pytest.raises(ValidationError):
        Constraints(max_eta_minutes=2_147_483_648)


def _schema_of(operation, status):
    return operation["responses"][status]["content"]["application/json"]["schema"]


def test_the_export_describes_errors_as_the_app_sends_them():
    paths = build()["paths"]
    envelope = {"$ref": "#/components/schemas/ErrorEnvelope"}
    add = paths["/api/cart/items"]["post"]
    for status in ("401", "403", "404", "409", "412", "422", "429", "503"):
        assert _schema_of(add, status) == envelope, status
    assert "HTTPValidationError" not in json.dumps(paths)
