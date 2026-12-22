import json

from scripts.export_openapi import TARGET, build


def test_committed_openapi_matches_the_code():
    assert json.loads(TARGET.read_text()) == json.loads(json.dumps(build()))
