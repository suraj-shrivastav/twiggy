import json

import pytest

from app.core.settings import Settings
from app.main import create_app
from scripts.export_openapi import TARGET, build, merge


def test_committed_openapi_matches_the_code():
    assert json.loads(TARGET.read_text()) == json.loads(json.dumps(build()))


def test_export_never_overwrites_a_served_component():
    served = create_app(Settings(_env_file=None)).openapi()["components"]["schemas"]
    exported = build()["components"]["schemas"]
    assert {name: exported[name] for name in served} == served


def test_export_refuses_two_different_models_under_one_name():
    served = {"Thing": {"properties": {"a": {"type": "string"}}}}
    with pytest.raises(ValueError, match="Thing"):
        merge(served, {"Thing": {"properties": {"b": {"type": "string"}}}})
