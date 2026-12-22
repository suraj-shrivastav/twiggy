"""Write contracts/openapi.json: live routes plus contract-only chat payloads."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from pydantic.json_schema import models_json_schema

from app.core import chat_contracts, contracts
from app.core.settings import Settings
from app.main import create_app

TARGET = Path(__file__).resolve().parents[1] / "contracts" / "openapi.json"


def build() -> dict[str, Any]:
    schema = create_app(Settings(_env_file=None)).openapi()
    models: list[type[BaseModel]] = [m for pair in contracts.TOOL_SCHEMAS.values() for m in pair]
    models += [chat_contracts.TurnRequest, chat_contracts.StreamEvent, chat_contracts.TurnStatus]
    models += list(chat_contracts.EVENT_PAYLOADS.values())
    unique = list(dict.fromkeys(models))
    _, defs = models_json_schema(
        [(m, "validation") for m in unique], ref_template="#/components/schemas/{model}"
    )
    components = schema.setdefault("components", {}).setdefault("schemas", {})
    components.update(defs.get("$defs", {}))
    schema["x-contract-only"] = ["TurnRequest", "StreamEvent", "TurnStatus"]
    return schema


if __name__ == "__main__":
    TARGET.write_text(json.dumps(build(), indent=2, sort_keys=True) + "\n")
